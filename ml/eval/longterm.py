"""Four-visit external benchmark. No external participants enter fitting or calibration."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from secrets import token_bytes

import numpy as np
from noha.crossday import MIN_CLEAN, reading
from noha.encoder import Matrix
from noha.joint import JointEncoder
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import longterm, visits
from ml.eval import crossday, sealed
from ml.eval.baseline import FAR_TARGET
from ml.eval.recovery import recover_probe
from ml.eval.visits import CALIBRATION, TRAIN
from ml.train import joint, longitudinal

OUTPUT = Path(__file__).parents[1] / "metrics" / "longterm.local.json"
RUNS = 3
SOURCE_INDICES = [visits.CAP_CHANNELS.index(c) for c in longterm.CHANNELS]


def _source(person: int, session: int) -> Matrix:
    """Match the four electrode names and native FCz reference in ds004148."""

    def condition(closed: bool) -> Matrix:
        if session == 2:
            x = visits.repeat(person, 2, 1, full=True, closed=closed)
        else:
            x = visits.load(person, session, full=True, closed=closed)
        return x[SOURCE_INDICES]

    return np.stack([condition(False), condition(True)])


def _capture(model: JointEncoder, pair: Matrix) -> Matrix | None:
    # Loader exceptions, checksums and incomplete records must abort the experiment.
    try:
        return reading(model, pair)
    except (ValueError, np.linalg.LinAlgError):
        return None


def train() -> JointEncoder:
    """Keep the fixed joint recipe and change only its four physical inputs."""
    if TRAIN != range(1, 33):
        raise ValueError("Unexpected development group")
    pairs = np.asarray([[_source(s, visit) for visit in (1, 3)] for s in TRAIN])
    return joint.fit(
        longitudinal.extract(pairs[:, :, 0], "open"),
        longitudinal.extract(pairs[:, :, 1], "closed"),
    )


def calibrate(model: JointEncoder) -> dict[str, float]:
    """Estimate the cutoff from the original study before opening the external cohort."""
    if CALIBRATION != range(33, 45):
        raise ValueError("Unexpected calibration group")
    records = []
    for person in CALIBRATION:
        first, second, probe = (_capture(model, _source(person, s)) for s in (1, 2, 3))
        enrollment = None if first is None or second is None else np.stack([first, second])
        records.append(crossday.Record(enrollment, (probe,)))
    return sealed.fit_cutoff(records)


def issue(model: JointEncoder, cutoff: float) -> tuple[list[list[sealed.Local | None]], int]:
    """Finish every enrollment from the first two visits before reading any return."""
    galleries: list[list[sealed.Local | None]] = [[] for _ in range(RUNS)]
    unusable = 0
    profile = DayProfile(cutoff)
    for person in longterm.PEOPLE:
        first, second = (_capture(model, longterm.load(person, k)) for k in (1, 2))
        if first is None or second is None:
            unusable += 1
            for gallery in galleries:
                gallery.append(None)
            continue
        for gallery in galleries:
            device = token_bytes(32)
            try:
                record = Credential.enroll(np.stack([first, second]), device, profile=profile)
            except ValueError as error:
                if str(error) != "Insufficient reliable bits":
                    raise
                gallery.append(None)
                continue
            gallery.append(sealed.Local(device, record.commitment, record.sealed))
    return galleries, unusable


@dataclass
class Counts:
    attempts: int = 0
    unusable: int = 0
    verified: int = 0


def verify(
    gallery: list[sealed.Local | None],
    unusable: int,
    returns: dict[int, list[Matrix | None]],
) -> dict[str, object]:
    """Require a new ML-DSA signature under the enrolled commitment on each comparison."""
    n = len(gallery)
    failures = gallery.count(None)
    if (
        set(returns) != {3, 4}
        or any(len(rows) != n for rows in returns.values())
        or not 0 <= unusable <= failures
        or n < 2
    ):
        raise ValueError("Incomplete external roster")
    hits = [0] * n
    results = {}
    for ordinal in (3, 4):
        same, different = Counts(), Counts()
        for i, owner in enumerate(gallery):
            if owner is None:
                continue
            current = owner.restore() if ordinal == 4 else owner
            for j, probe in enumerate(returns[ordinal]):
                counts = same if i == j else different
                counts.attempts += 1
                if probe is None:
                    counts.unusable += 1
                elif recover_probe(current.reopen(), current.device, probe):
                    counts.verified += 1
                    hits[i] += int(i == j)
        results[str(ordinal)] = {"genuine": asdict(same), "different": asdict(different)}
    return {
        "enrollment_attempts": n,
        "enrolled": n - failures,
        "enrollment_unusable": unusable,
        "enrollment_gate_failures": failures - unusable,
        "by_visit_ordinal": results,
        "verified_both_returns": hits.count(2),
        "genuine_verified_including_failed_enrollments": sum(hits),
        "genuine_opportunities_including_failed_enrollments": 2 * n,
    }


def report() -> dict[str, object]:
    model = train()
    calibration = calibrate(model)
    galleries, unusable = issue(model, calibration["cutoff"])
    returns = {
        ordinal: [_capture(model, longterm.load(person, ordinal)) for person in longterm.PEOPLE]
        for ordinal in (3, 4)
    }
    return {
        "mode": "replay",
        "scope": "External four-visit lab-cap replay. No live challenge, accounts or ledger.",
        "source_dataset": "OpenNeuro ds004148",
        "external_dataset": "OpenNeuro ds007176 v1.0.2",
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "external_subjects": len(longterm.PEOPLE),
        "model": "JointEncoder",
        "channels": list(longterm.CHANNELS),
        "reference": "FCz",
        "conditions": ["eyes open", "eyes closed"],
        "seconds_per_condition": 60,
        "minimum_clean_four_second_windows": MIN_CLEAN,
        "enrollment_visit_ordinals": [1, 2],
        "probe_visit_ordinals": [3, 4],
        "restore_before_visit_ordinal": 4,
        "calibration_target_far": FAR_TARGET,
        "calibration": calibration,
        "runs": [verify(gallery, unusable, returns) for gallery in galleries],
    }


if __name__ == "__main__":
    payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload)
    print(payload, end="")
