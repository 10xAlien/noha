"""Offline cross-month matcher and signature recovery with the fixed VisitMetric protocol."""

import json
from dataclasses import dataclass
from pathlib import Path

from noha.encoder import DURATIONS, Matrix, normalize
from noha.matching import ENROLL, PROBE
from noha.permanence import VisitMetric, features

from data import visits
from ml.eval import baseline, recovery
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN, _windows
from ml.train.permanence import fit

OUTPUT = Path(__file__).parents[1] / "metrics" / "visit_recovery.json"


@dataclass(frozen=True)
class VisitEncoder:
    """Adapter for the offline evaluator. No weights or templates are written to disk."""

    metric: VisitMetric
    thresholds: dict[int, float]

    def embed(self, samples: Matrix) -> Matrix:
        return normalize(self.metric.project(features(samples)).mean(axis=0))

    def threshold(self, seconds: int) -> float:
        if seconds not in self.thresholds:
            raise ValueError("Unsupported verification duration")
        return self.thresholds[seconds]


def calibrate(metric: VisitMetric, recordings: Matrix) -> VisitEncoder:
    """Use the same paired trials and duration-specific cutoffs as the fixed split."""
    valid = metric.project(_windows(recordings, features))
    cutoffs = {s: baseline.trials(valid, s // 4).cutoff() for s in DURATIONS}
    return VisitEncoder(metric, cutoffs)


def report() -> dict[str, object]:
    """Fit, calibrate and evaluate on separate participants, in that order."""
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    metric = fit(_windows(visits.cohort(TRAIN), features))
    model = calibrate(metric, visits.cohort(CALIBRATION))
    return {
        "mode": "replay",
        "model": "VisitMetric",
        "dataset": "OpenNeuro ds004148",
        "scope": "Exploratory offline cross-month signature recovery. No liveness or ledger.",
        "gate": "Single enrollment attempt with fresh random keys and projection per subject.",
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "held_out_subjects": len(HELD_OUT),
        "calibration_far_target": baseline.FAR_TARGET,
        "enrollment_seconds": ENROLL,
        "probe_seconds": PROBE,
        "blocks_per_recording": recovery.BLOCKS,
        "measurements": recovery.evaluate(model, visits.cohort(HELD_OUT)),
    }


if __name__ == "__main__":
    result = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print(f"Saved one randomized cross-month recovery experiment to {OUTPUT.name}")
