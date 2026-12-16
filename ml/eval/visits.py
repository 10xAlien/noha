"""Chronological verification across two lab visits, using OpenNeuro ds004148."""

import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
from noha.encoder import DURATIONS, SAMPLE_RATE, Encoder, Matrix, spectral_features

from data import visits
from ml.eval import baseline
from ml.eval.metric import BOOTSTRAPS, summarize
from ml.train.metric import fit

TRAIN = range(1, 33)
CALIBRATION = range(33, 45)
HELD_OUT = range(45, 61)
OUTPUT = Path(__file__).parents[1] / "metrics" / "visits.json"


def _windows(data: Matrix, transform: Callable[[Matrix], Matrix]) -> Matrix:
    if data.ndim != 4 or data.shape[1:] != (2, 4, 60 * SAMPLE_RATE):
        raise ValueError("Expected complete pairs of 60-second visits")
    return np.asarray([[transform(session) for session in pair] for pair in data])


def calibrate(
    representations: dict[str, Matrix], transferred: Encoder
) -> dict[tuple[str, int], float]:
    """Freeze original cross-condition cutoffs for transfer, fit the other two locally."""
    return {
        (name, seconds): (
            transferred.threshold(seconds)
            if name == "transfer"
            else baseline.trials(x, seconds // 4).cutoff()
        )
        for name, x in representations.items()
        for seconds in DURATIONS
    }


def report() -> dict[str, object]:
    """Fit, calibrate and test in order, with no saved templates or per-subject outcomes."""
    if sorted([*TRAIN, *CALIBRATION, *HELD_OUT]) != list(range(1, 61)):
        raise ValueError("Expected a disjoint partition of every ds004148 participant")
    original = Encoder.load()
    training = visits.cohort(TRAIN)
    center, axes = fit(_windows(training, spectral_features))
    validation = visits.cohort(CALIBRATION)
    reference = _windows(validation, baseline.features)
    mean = reference[:, 0].mean(axis=(0, 1))
    scale = np.maximum(reference[:, 0].std(axis=(0, 1)), 1e-8)

    def representations(data: Matrix, fixed: Matrix) -> dict[str, Matrix]:
        x = _windows(data, spectral_features)
        return {
            "reference": (fixed - mean) / scale,
            "transfer": (x - original.center) @ original.projection,
            "refit": (x - center) @ axes,
        }

    cutoffs = calibrate(representations(validation, reference), original)
    test = visits.cohort(HELD_OUT)
    count = len(HELD_OUT)
    draws = np.random.default_rng(0).integers(count, size=(BOOTSTRAPS, count))
    measurements: dict[str, float] = {}
    for name, values in representations(test, _windows(test, baseline.features)).items():
        for seconds in DURATIONS:
            trials = baseline.trials(values, seconds // 4)
            row = summarize(trials, cutoffs[name, seconds], draws)
            for key, value in row.items():
                measurements[f"{name}_{seconds}s_{key}"] = value
    return {
        "mode": "replay",
        "dataset": "OpenNeuro ds004148",
        "scope": "Eyes-open rest, session 1 enrollment and session 3 verification a month later.",
        "channels": list(visits.CHANNELS),
        "training_subjects_refit": len(TRAIN),
        "calibration_subjects_reference_and_refit": len(CALIBRATION),
        "held_out_subjects": count,
        "transfer": "Frozen noha-metric-v1 with original PhysioNet thresholds",
        "calibration_far_target": baseline.FAR_TARGET,
        "bootstrap_probe_samples": BOOTSTRAPS,
        "runs_with_absolute_excursions_above_1mv": sum(
            int(np.any(np.abs(group) > 1e-3, axis=(-2, -1)).sum())
            for group in (training, validation, test)
        ),
        "measurements": measurements,
    }


if __name__ == "__main__":
    result = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print(f"Saved aggregate cross-visit comparison to {OUTPUT.name}")
