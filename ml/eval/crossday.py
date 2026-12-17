"""Repeated cross-month unlocks, with a single fixed credential per owner and run."""

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from secrets import token_bytes

import numpy as np
from noha.cap import CapEncoder
from noha.crossday import MIN_CLEAN, Model, Outcome, Trial, reading
from noha.encoder import Matrix, normalize

from data import visits
from ml.eval.baseline import FAR_TARGET, Trials
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train import cap, longitudinal

OUTPUT = Path(__file__).parents[1] / "metrics" / "crossday.local.json"
MINUTES = (1, 2, 3)


@dataclass(frozen=True, repr=False)
class Record:
    enrollment: Matrix | None
    probes: tuple[Matrix | None, ...]


def capture(model: Model, person: int, session: int, minute: int) -> Matrix | None:
    lab = isinstance(model, CapEncoder)

    def stream(closed: bool) -> Matrix:
        if session != 2 and minute == 1:
            return visits.load(person, session, full=lab, closed=closed)
        return visits.repeat(person, session, minute, full=lab, closed=closed)

    pair = np.stack([stream(False), stream(True)])
    # I/O, checksum and range errors must abort the experiment.
    try:
        return reading(model, pair)
    except (ValueError, np.linalg.LinAlgError):
        return None


def collect(model: Model, people: range) -> list[Record]:
    if people not in (CALIBRATION, HELD_OUT):
        raise ValueError("Unexpected identity partition")
    minutes = MINUTES if people == HELD_OUT else (1,)
    records = []
    for person in people:
        first = capture(model, person, 1, 1)
        second = capture(model, person, 2, 1)
        enrollment = None if first is None or second is None else np.stack([first, second])
        probes = tuple(capture(model, person, 3, m) for m in minutes)
        records.append(Record(enrollment, probes))
    return records


def calibrate(records: list[Record]) -> dict[str, int | float]:
    """Match day-one pooling and quality rules on the separate calibration identities."""
    different = []
    for i, owner in enumerate(records):
        if owner.enrollment is None:
            continue
        template = normalize(normalize(owner.enrollment).mean(axis=0))
        for j, claimant in enumerate(records):
            (probe,) = claimant.probes
            if i != j and probe is not None:
                different.append(float(probe @ template))
    if len(different) < 1 / FAR_TARGET:
        raise ValueError("Insufficient calibration comparisons")
    scores = np.asarray(different)
    cutoff = Trials(np.empty(0), scores).cutoff()
    if not 0 < cutoff <= 1:
        raise ValueError("Invalid calibrated threshold")
    return {
        "cutoff": cutoff,
        "comparisons": len(different),
        "accepted": int((scores >= cutoff).sum()),
    }


@dataclass
class Counts:
    attempts: int = 0
    unusable: int = 0
    matched: int = 0
    verified: int = 0

    def add(self, result: Outcome | None) -> None:
        self.attempts += 1
        self.unusable += int(result is None)
        self.matched += int(result in (Outcome.SEALED, Outcome.VERIFIED))
        self.verified += int(result == Outcome.VERIFIED)


def evaluate(records: list[Record], cutoff: float) -> dict[str, object]:
    """Attempt every claimant once per reading. No retry, adaptation or fallback."""
    genuine, different = Counts(), Counts()
    followup_genuine, followup_different = Counts(), Counts()
    histogram = [0] * (len(MINUTES) + 1)
    unusable = gate_failures = 0
    for i, owner in enumerate(records):
        if owner.enrollment is None:
            unusable += 1
            continue
        device = token_bytes(32)
        try:
            trial = Trial.enroll(owner.enrollment, device, cutoff)
        except ValueError as error:
            if str(error) != "Insufficient reliable bits":
                raise
            gate_failures += 1
            continue

        successes = 0
        for j, claimant in enumerate(records):
            for minute, probe in zip(MINUTES, claimant.probes, strict=True):
                outcome = trial.check(probe, device) if probe is not None else None
                (genuine if i == j else different).add(outcome)
                if minute > 1:
                    (followup_genuine if i == j else followup_different).add(outcome)
                successes += int(i == j and outcome == Outcome.VERIFIED)
        histogram[successes] += 1
        del trial, device
    return {
        "enrolled": sum(histogram),
        "enrollment_unusable": unusable,
        "enrollment_gate_failures": gate_failures,
        "genuine": asdict(genuine),
        "different": asdict(different),
        "minutes_2_3_genuine": asdict(followup_genuine),
        "minutes_2_3_different": asdict(followup_different),
        "owners_by_verified_count_0_to_3": histogram,
        "verified_including_enrollment_failures": round(
            genuine.verified / (len(records) * 3), 6
        ),
    }


def experiment(model: Model, runs: int) -> dict[str, object]:
    calibration = calibrate(collect(model, CALIBRATION))
    records = collect(model, HELD_OUT)
    return {
        "calibration": calibration,
        "runs": [evaluate(records, calibration["cutoff"]) for _ in range(runs)],
    }


def report(*, compare: bool = False) -> dict[str, object]:
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    result = {
        "mode": "replay",
        "dataset": "OpenNeuro ds004148",
        "scope": "Exploratory cross-month ML-DSA verification with public EEG. No liveness or transactions.",
        "enrollment_sessions": [1, 2],
        "probe_session": 3,
        "probe_minutes": list(MINUTES),
        "conditions": ["open", "closed"],
        "seconds_per_condition": 60,
        "minimum_clean_epochs": MIN_CLEAN,
        "target_calibration_far": FAR_TARGET,
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "evaluation_subjects": len(HELD_OUT),
        "profile": "drift-v1",
        "four_positions": experiment(longitudinal.train("both"), 3 if compare else 1),
    }
    if compare:
        result["lab_cap_61"] = experiment(cap.train("paired"), 3)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Run both montages with three fresh credentials each",
    )
    args = parser.parse_args()
    summary = report(compare=args.compare)
    payload = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    if args.compare:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(payload)
    print(payload, end="")
