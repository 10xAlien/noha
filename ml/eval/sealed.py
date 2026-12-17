"""Cross-day verification with a restored final reading. Offline only."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from secrets import token_bytes

import numpy as np
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
from noha.crossday import Model
from noha.encoder import Matrix
from noha.vault import drift
from noha.vault.gate import Credential
from noha.vault.projection import WORD

from ml.eval import crossday
from ml.eval.baseline import FAR_TARGET, Trials
from ml.eval.recovery import recover_probe
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train import joint, longitudinal

OUTPUT = Path(__file__).parents[1] / "metrics" / "sealed.local.json"
CALIBRATION_DRAWS = 5
LAST = (4, 5)
# Freeze the original joint calibration. Local research reruns cannot move this cutoff.
DEMO_CUTOFF = 1.1175067165850199


def calibrate(model: Model) -> dict[str, float]:
    """Use separate helpers on the calibration identities only."""
    return fit_cutoff(crossday.collect(model, CALIBRATION))


def fit_cutoff(records: list[crossday.Record]) -> dict[str, float]:
    values = []
    for i, owner in enumerate(records):
        if owner.enrollment is None:
            continue
        for _ in range(CALIBRATION_DRAWS):
            # Adding a simplex codeword only permutes the 16 candidates.
            helper = drift.mask(owner.enrollment, np.zeros(WORD, np.uint8))
            for j, other in enumerate(records):
                (probe,) = other.probes
                if i != j and probe is not None:
                    values.append(drift._confidence(helper, probe))
    if len(values) < CALIBRATION_DRAWS / FAR_TARGET:
        raise ValueError("Insufficient calibration comparisons")
    scores = np.array(values)
    cutoff = Trials(np.empty(0), scores).cutoff()
    return {
        "cutoff": cutoff,
        "draws": CALIBRATION_DRAWS,
        "comparisons": len(values),
        "accepted": int((scores >= cutoff).sum()),
    }


@dataclass(frozen=True, slots=True, repr=False)
class Local:
    """Only the disposable, separate device factor and sealed bytes survive enrollment."""

    device: bytes
    commitment: bytes
    sealed: bytes

    def reopen(self) -> Credential:
        return Credential(self.commitment, self.sealed)

    def restore(self) -> "Local":
        recovery = MLKEM768PrivateKey.generate()
        backup = self.reopen().backup(self.device, recovery.public_key())
        new_device = token_bytes(32)
        rebound = Credential.restore(backup, recovery, self.commitment, new_device)
        if rebound.commitment != self.commitment or rebound.sealed == self.sealed:
            raise RuntimeError("Backup did not preserve and rebind the signer")
        return Local(new_device, self.commitment, rebound.sealed)


def issue(model: Model, cutoff: float, runs: int) -> list[list[Local | None]]:
    """Enroll the whole gallery before loading any evaluation probe."""
    galleries: list[list[Local | None]] = [[] for _ in range(runs)]
    profile = drift.DayProfile(cutoff)
    for person in HELD_OUT:
        first = crossday.capture(model, person, 1, 1)
        second = crossday.capture(model, person, 2, 1)
        for gallery in galleries:
            if first is None or second is None:
                gallery.append(None)
                continue
            device = token_bytes(32)
            try:
                record = Credential.enroll(np.stack([first, second]), device, profile=profile)
            except ValueError as error:
                if str(error) != "Insufficient reliable bits":
                    raise
                gallery.append(None)
                continue
            gallery.append(Local(device, record.commitment, record.sealed))
    return galleries


def verify(
    gallery: list[Local | None],
    probes: dict[int, list[Matrix | None]],
    *,
    confirmation: tuple[int, int] = LAST,
) -> dict[str, object]:
    """Sign a random digest for each comparison and verify against the original commitment."""
    n = len(gallery)
    enrolled = sum(owner is not None for owner in gallery)
    if not set(confirmation).issubset(probes) or any(
        len(rows) != n for rows in probes.values()
    ):
        raise ValueError("Incomplete return roster")
    hits = np.zeros(n, dtype=int)
    final_hits = np.zeros(n, dtype=int)
    by_minute = {}
    for minute, readings in probes.items():
        genuine = different = rejected = 0
        for i, initial in enumerate(gallery):
            if initial is None:
                continue
            current = initial.restore() if minute == 5 else initial
            for j, reading in enumerate(readings):
                if reading is None:
                    rejected += int(i == j)
                    continue
                proof = recover_probe(current.reopen(), current.device, reading)
                if i == j:
                    genuine += int(proof)
                    hits[i] += int(proof)
                    if minute in confirmation:
                        final_hits[i] += int(proof)
                else:
                    different += int(proof)
        by_minute[str(minute)] = {
            "genuine_verified": genuine,
            "genuine_attempts": enrolled,
            "genuine_unusable": rejected,
            "different_verified": different,
            "different_attempts": enrolled * (n - 1),
            "different_unusable": sum(v is None for v in readings) * enrolled - rejected,
        }
    return {
        "enrolled": enrolled,
        "enrollment_failures": n - enrolled,
        "by_minute": by_minute,
        "verified_both_final_readings": int((final_hits == len(confirmation)).sum()),
        "verified_every_reading": int((hits == len(probes)).sum()),
    }


def experiment(model: Model, *, compare: bool) -> dict[str, object]:
    calibration = calibrate(model) if compare else {"cutoff": DEMO_CUTOFF}
    galleries = issue(model, calibration["cutoff"], 3 if compare else 1)
    minutes = (*crossday.MINUTES, *LAST) if compare else LAST
    probes = {
        m: [crossday.capture(model, person, 3, m) for person in HELD_OUT] for m in minutes
    }
    return {
        "calibration": calibration,
        "runs": [verify(gallery, probes) for gallery in galleries],
    }


def report(*, compare: bool = False) -> dict[str, object]:
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    result = {
        "mode": "replay",
        "scope": "Offline four-position cross-month signatures. No live presence or ledger.",
        "dataset": "OpenNeuro ds004148",
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "final_minutes": list(LAST),
        "restore_before_minute": 5,
        "conditions": ["open", "closed"],
        "seconds_per_condition": 60,
        "calibration_target_far": FAR_TARGET,
        "evaluation_subjects": len(HELD_OUT),
        "joint": experiment(joint.train(), compare=compare),
    }
    if compare:
        result["paired"] = experiment(longitudinal.train("both"), compare=True)
    return result


def display(report: dict) -> str:
    """Show denominators and verification results without exposing individual outcomes."""
    run = report["joint"]["runs"][0]
    n = run["enrolled"]
    lines = [
        f"Enrolled {n}/{report['evaluation_subjects']} participants from two day-one sessions.",
        "Each return reading pairs 60 seconds eyes open with 60 seconds eyes closed.",
    ]
    for minute, label in (("4", "Reopened credential"), ("5", "Restored from ML-KEM backup")):
        row = run["by_minute"][minute]
        lines.append(
            f"{label} verified {row['genuine_verified']}/{row['genuine_attempts']} genuine "
            f"and {row['different_verified']}/{row['different_attempts']} wrong-person attempts."
        )
    lines.append(
        f"Both readings verified for {run['verified_both_final_readings']}/{n} enrolled participants."
    )
    lines.append(
        "Research only. Other participants unlocked credentials in the five-reading study."
    )
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Repeat three times with both encoders and all five readings",
    )
    args = parser.parse_args()
    if not args.compare:
        print(
            "REPLAY · OpenNeuro ds004148 · four lab-cap positions · no liveness or ledger",
            flush=True,
        )
        print("Preparing public recordings with the original joint-model cutoff…", flush=True)
    result = report(compare=args.compare)
    payload = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.compare:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(payload)
        print(payload, end="")
    else:
        print(display(result))
