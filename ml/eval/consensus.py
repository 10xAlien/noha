"""Paired offline comparison of a fixed first read with a robust three-read decision."""

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from secrets import token_bytes

import numpy as np
from noha.crossday import MIN_CLEAN
from noha.encoder import SAMPLE_RATE, WINDOW, Matrix, normalize
from noha.joint import JointEncoder
from noha.matching import usable
from noha.vault import drift
from noha.vault.gate import Credential
from noha.vault.projection import WORD

from data import visits
from ml.eval.baseline import FAR_TARGET, Trials
from ml.eval.recovery import recover_probe
from ml.eval.sealed import CALIBRATION_DRAWS, Local
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train import joint

OUTPUT = Path(__file__).parents[1] / "metrics" / "consensus.local.json"
MINUTES = (1, 2, 3, 4, 5)
CALIBRATION_MINUTES = (1, 2)
RUNS = 3
BLOCKS = 3
MIN_BLOCK_CLEAN = 4
SECONDS = 20


@dataclass(frozen=True, repr=False)
class Reading:
    single: Matrix | None
    consensus: Matrix | None


def median(vectors: Matrix) -> Matrix:
    """Normalize the smoothed Euclidean geometric median of the valid block directions."""
    if vectors.ndim != 2 or len(vectors) not in (2, 3):
        raise ValueError("Expected two or three readings")
    directions = normalize(vectors)
    center = directions.mean(axis=0)
    for _ in range(32):
        distances = np.linalg.norm(directions - center, axis=1)
        center = np.average(directions, axis=0, weights=1 / np.maximum(distances, 1e-6))
    return normalize(center)


def measure(model: JointEncoder, pair: Matrix) -> Reading:
    """One preselected block versus one pooled decision. No best-of-three retries."""
    if pair.shape != (2, 4, BLOCKS * SECONDS * SAMPLE_RATE) or pair.dtype.kind != "f":
        raise ValueError("Expected two full one-minute recordings in volts")
    directions: list[Matrix | None] = []
    clean_total = 0
    for block in np.split(pair, BLOCKS, axis=-1):
        clean = np.array(
            [
                all(usable(stream) for stream in epoch)
                for epoch in np.split(block, SECONDS * SAMPLE_RATE // WINDOW, axis=-1)
            ]
        )
        clean_total += int(clean.sum())
        direction = None
        if clean.sum() >= MIN_BLOCK_CLEAN and not np.array_equal(block[0], block[1]):
            try:
                direction = model.embed(block[..., np.repeat(clean, WINDOW)])
            except (ValueError, np.linalg.LinAlgError):
                pass
        directions.append(direction)
    valid = [v for v in directions if v is not None]
    combined = None
    if len(valid) >= 2 and clean_total >= MIN_CLEAN:
        try:
            combined = median(np.stack(valid))
        except ValueError:
            pass
    return Reading(directions[0], combined)


def capture(model: JointEncoder, person: int, session: int, minute: int) -> Reading:
    if person not in CALIBRATION and person not in HELD_OUT:
        raise ValueError("Unexpected evaluation participant")
    if not (session in (1, 2) and minute == 1 or session == 3 and minute in MINUTES):
        raise ValueError("Unexpected recording interval")

    def stream(closed: bool) -> Matrix:
        if session != 2 and minute == 1:
            return visits.load(person, session, closed=closed)
        return visits.repeat(person, session, minute, closed=closed)

    # Byte ranges and checksum failures abort the experiment, never a silent exclusion.
    return measure(model, np.stack([stream(False), stream(True)]))


def enrollment(model: JointEncoder, person: int) -> Matrix | None:
    first, second = (capture(model, person, s, 1).consensus for s in (1, 2))
    if first is None or second is None:
        return None
    return np.stack([first, second])


def calibrate(model: JointEncoder) -> dict:
    """One common cutoff, conservative for both arms on the same helper draws."""
    if CALIBRATION != range(33, 45):
        raise ValueError("Unexpected calibration roster")
    owners = [enrollment(model, s) for s in CALIBRATION]
    probes = [
        (j, capture(model, s, 3, minute))
        for j, s in enumerate(CALIBRATION)
        for minute in CALIBRATION_MINUTES
    ]
    scores: dict[str, list[float]] = {"single": [], "consensus": []}
    for i, owner in enumerate(owners):
        if owner is None:
            continue
        for _ in range(CALIBRATION_DRAWS):
            helper = drift.mask(owner, np.zeros(WORD, np.uint8))
            for j, pair in probes:
                if i == j:
                    continue
                for arm, probe in (("single", pair.single), ("consensus", pair.consensus)):
                    if probe is not None:
                        scores[arm].append(drift._confidence(helper, probe))
    if min(map(len, scores.values())) < CALIBRATION_DRAWS / FAR_TARGET:
        raise ValueError("Insufficient calibration comparisons")
    limits = {
        arm: Trials(np.empty(0), np.asarray(values)).cutoff() for arm, values in scores.items()
    }
    cutoff = max(limits.values())
    return {
        "cutoff": cutoff,
        "draws": CALIBRATION_DRAWS,
        "eligible_owners": sum(owner is not None for owner in owners),
        **{
            arm: {
                "candidate": limits[arm],
                "comparisons": len(values),
                "accepted_at_common_cutoff": sum(v >= cutoff for v in values),
            }
            for arm, values in scores.items()
        },
    }


def issue(model: JointEncoder, cutoff: float) -> tuple[list[list[Local | None]], int]:
    """Complete both day-one recordings for all galleries before reading day two."""
    galleries: list[list[Local | None]] = [[] for _ in range(RUNS)]
    unusable = 0
    for person in HELD_OUT:
        directions = enrollment(model, person)
        if directions is None:
            unusable += 1
            for gallery in galleries:
                gallery.append(None)
            continue
        for gallery in galleries:
            device = token_bytes(32)
            try:
                credential = Credential.enroll(
                    directions, device, profile=drift.DayProfile(cutoff)
                )
            except ValueError as error:
                if str(error) != "Insufficient reliable bits":
                    raise
                gallery.append(None)
                continue
            gallery.append(Local(device, credential.commitment, credential.sealed))
    return galleries, unusable


@dataclass
class Paired:
    attempts: int = 0
    single_unusable: int = 0
    consensus_unusable: int = 0
    single_only: int = 0
    consensus_only: int = 0
    both: int = 0
    neither: int = 0
    consensus_only_with_unusable_single: int = 0
    single_only_with_unusable_consensus: int = 0

    def add(self, pair: Reading, single: bool, consensus: bool) -> None:
        self.attempts += 1
        self.single_unusable += int(pair.single is None)
        self.consensus_unusable += int(pair.consensus is None)
        self.both += int(single and consensus)
        self.single_only += int(single and not consensus)
        self.consensus_only += int(consensus and not single)
        self.neither += int(not single and not consensus)
        self.consensus_only_with_unusable_single += int(consensus and pair.single is None)
        self.single_only_with_unusable_consensus += int(single and pair.consensus is None)

    def summary(self) -> dict[str, int]:
        return {
            **asdict(self),
            "single_verified": self.single_only + self.both,
            "consensus_verified": self.consensus_only + self.both,
            "single_failed": self.consensus_only + self.neither,
            "consensus_failed": self.single_only + self.neither,
        }


def verify(
    gallery: list[Local | None], unusable: int, probes: dict[int, list[Reading]]
) -> dict:
    """Pair outcomes within one sealed record. Always try both arms independently."""
    n = len(gallery)
    failures = gallery.count(None)
    if (
        n < 2
        or not 0 <= unusable <= failures
        or set(probes) != set(MINUTES)
        or any(len(rows) != n for rows in probes.values())
    ):
        raise ValueError("Incomplete consensus roster")
    counts = {"genuine": Paired(), "different": Paired()}
    every = np.zeros((n, 2), int)
    rows = {}
    for minute in MINUTES:
        current = {"genuine": Paired(), "different": Paired()}
        for i, initial in enumerate(gallery):
            if initial is None:
                continue
            active = initial.restore() if minute == 5 else initial
            for j, pair in enumerate(probes[minute]):
                single = pair.single is not None and recover_probe(
                    active.reopen(), active.device, pair.single
                )
                consensus = pair.consensus is not None and recover_probe(
                    active.reopen(), active.device, pair.consensus
                )
                kind = "genuine" if i == j else "different"
                counts[kind].add(pair, single, consensus)
                current[kind].add(pair, single, consensus)
                if i == j:
                    every[i] += [single, consensus]
        rows[str(minute)] = {kind: stats.summary() for kind, stats in current.items()}
    genuine = counts["genuine"].summary()
    return {
        "enrolled": n - failures,
        "enrollment_unusable": unusable,
        "enrollment_gate_failures": failures - unusable,
        "genuine": genuine,
        "different": counts["different"].summary(),
        "genuine_opportunities_including_failed_enrollments": len(MINUTES) * n,
        "single_failed_including_enrollment": len(MINUTES) * n - genuine["single_verified"],
        "consensus_failed_including_enrollment": len(MINUTES) * n
        - genuine["consensus_verified"],
        "single_every_minute": int((every[:, 0] == len(MINUTES)).sum()),
        "consensus_every_minute": int((every[:, 1] == len(MINUTES)).sum()),
        "by_minute": rows,
    }


# First calibration draw on the two available calibration minutes. Never recalibrate
# on the reused evaluation cohort, even if a later development run suggests a change.
FROZEN = {
    "cutoff": 1.154985430450035,
    "draws": 5,
    "eligible_owners": 12,
    "single": {
        "candidate": 0.9677355848395007,
        "comparisons": 1045,
        "accepted_at_common_cutoff": 0,
    },
    "consensus": {
        "candidate": 1.154985430450035,
        "comparisons": 1155,
        "accepted_at_common_cutoff": 11,
    },
}


def report() -> dict:
    if (TRAIN, CALIBRATION, HELD_OUT) != (range(1, 33), range(33, 45), range(45, 61)):
        raise ValueError("Unexpected study partition")
    model = joint.train()
    galleries, failed = issue(model, FROZEN["cutoff"])
    probes = {m: [capture(model, person, 3, m) for person in HELD_OUT] for m in MINUTES}
    return {
        "mode": "replay",
        "scope": "Exploratory paired comparison on reused participants. No live signing or ledger.",
        "dataset": "OpenNeuro ds004148",
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "evaluation_subjects": len(HELD_OUT),
        "model": "JointEncoder",
        "channels": list(visits.CHANNELS),
        "conditions": ["eyes open", "eyes closed"],
        "seconds_per_block_per_condition": SECONDS,
        "minimum_clean_epochs_per_block": MIN_BLOCK_CLEAN,
        "minimum_clean_epochs_per_consensus": MIN_CLEAN,
        "single_block": 1,
        "consensus_blocks": [1, 2, 3],
        "minimum_usable_blocks": 2,
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "calibration_minutes": list(CALIBRATION_MINUTES),
        "evaluation_minutes": list(MINUTES),
        "restore_before_minute": 5,
        "target_calibration_far": FAR_TARGET,
        "calibration": FROZEN,
        "runs": [verify(gallery, failed, probes) for gallery in galleries],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibration-only", action="store_true")
    if parser.parse_args().calibration_only:
        print(json.dumps(calibrate(joint.train()), indent=2, allow_nan=False))
    else:
        payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(payload)
        print(payload, end="")
