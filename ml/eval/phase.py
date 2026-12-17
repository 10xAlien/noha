"""Offline test of spectral shape and phase with a previously fixed helper cutoff."""

import argparse
import json
from pathlib import Path

import numpy as np

from ml.eval import baseline, crossday, joint, sealed
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train import longitudinal, phase

CUTOFF = 0.8375191198884061
OUTPUT = Path(__file__).parents[1] / "metrics" / "phase.local.json"


def development() -> dict[str, object]:
    """No quality filtering or signature path, same folds as the joint comparison."""
    if TRAIN != range(1, 33):
        raise ValueError("Unexpected development group")
    cohort = phase.extract(longitudinal.recordings(TRAIN, "both"))
    runs: list[dict[str, dict[str, float]]] = []
    for folds in joint.partitions():
        scores: dict[str, list[baseline.Trials]] = {"joint": [], "phase": []}
        for test in folds:
            model = cohort.fit(np.delete(np.arange(32), test))
            pooled = np.stack(
                [
                    model.pool(cohort.paired[j, k], cohort.shape[j, k], cohort.phase[j, k])
                    for j in test
                    for k in (0, 1)
                ]
            ).reshape(len(test), 2, -1)
            base = model.base.pool(cohort.paired[test, :, 0], cohort.paired[test, :, 1])
            for name, x in (("joint", base), ("phase", pooled)):
                sims = x[:, 1] @ x[:, 0].T
                same = np.eye(len(test), dtype=bool)
                scores[name].append(baseline.Trials(sims[same], sims[~same]))
        runs.append({name: joint.rates(trials) for name, trials in scores.items()})
    return {
        "mode": "replay",
        "scope": "Development only. Descriptive ROC points.",
        "genuine_per_partition": 32,
        "different_per_partition": 224,
        "repeats": len(runs),
        "seed": joint.SEED,
        "means": {
            name: {k: round(float(np.mean([row[name][k] for row in runs])), 6) for k in rates}
            for name, rates in runs[0].items()
        },
    }


def report() -> dict[str, object]:
    if TRAIN != range(1, 33) or CALIBRATION != range(33, 45) or HELD_OUT != range(45, 61):
        raise ValueError("Unexpected identity partitions")
    model = phase.train()
    galleries = sealed.issue(model, CUTOFF, 3)
    probes = {
        m: [crossday.capture(model, person, 3, m) for person in HELD_OUT] for m in range(1, 6)
    }
    return {
        "mode": "replay",
        "scope": "Research only. Reused identities and recordings. No liveness or payments.",
        "dataset": "OpenNeuro ds004148",
        "model": "PhaseEncoder",
        "training_subjects": 32,
        "calibration_subjects": 12,
        "evaluation_subjects": 16,
        "conditions": ["open", "closed"],
        "seconds_per_condition": 60,
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "restore_before_minute": 5,
        "calibration": {"cutoff": CUTOFF, "draws": 5, "comparisons": 660, "accepted": 6},
        "runs": [sealed.verify(g, probes) for g in galleries],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--calibration-only", action="store_true")
    mode.add_argument("--development-only", action="store_true")
    args = parser.parse_args()
    if args.development_only:
        print(json.dumps(development(), indent=2, allow_nan=False))
    elif args.calibration_only:
        print(json.dumps(sealed.calibrate(phase.train()), indent=2))
    else:
        payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(payload)
        print(payload, end="")
