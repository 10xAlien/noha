"""Exploratory cross-month evaluation after inspection of the first visit comparison."""

import json
from pathlib import Path

import numpy as np
from noha.encoder import DURATIONS, Matrix
from noha.permanence import features

from data import visits
from ml.eval import baseline
from ml.eval.metric import BOOTSTRAPS, summarize
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN, _windows
from ml.train.permanence import fit

OUTPUT = Path(__file__).parents[1] / "metrics" / "permanence.json"


def development(data: Matrix) -> dict[str, float]:
    """Estimate pooled out-of-fold EER within development identities only."""
    results: dict[int, list[baseline.Trials]] = {s: [] for s in DURATIONS}
    for test in np.split(np.arange(len(data)), 4):
        model = fit(np.delete(data, test, axis=0))
        encoded = model.project(data[test])
        for seconds in DURATIONS:
            results[seconds].append(baseline.trials(encoded, seconds // 4))
    rates: dict[str, float] = {}
    for seconds, folds in results.items():
        combined = baseline.Trials(
            np.concatenate([fold.genuine for fold in folds]),
            np.concatenate([fold.impostor for fold in folds]),
        )
        rates[f"{seconds}s_eer"] = round(combined.equal_error_rate(), 6)
    return rates


def compare(
    train: Matrix, calibration: Matrix, test: Matrix, *, intervals: bool
) -> dict[str, float]:
    """Select duration-specific cutoffs before projecting any test features."""
    model = fit(train)
    valid = model.project(calibration)
    thresholds = {s: baseline.trials(valid, s // 4).cutoff() for s in DURATIONS}
    encoded = model.project(test)
    draws = np.random.default_rng(0).integers(len(test), size=(BOOTSTRAPS, len(test)))
    results: dict[str, float] = {}
    for seconds, threshold in thresholds.items():
        scores = baseline.trials(encoded, seconds // 4)
        if intervals:
            row = summarize(scores, threshold, draws)
        else:
            row = {
                "eer": scores.equal_error_rate(),
                "far": float(np.mean(scores.impostor >= threshold)),
                "frr": float(np.mean(scores.genuine < threshold)),
            }
        for key, value in row.items():
            results[f"permanence_{seconds}s_{key}"] = value
    return results


def rotation(data: Matrix) -> dict[str, float]:
    """Test each identity once, with distinct enrollment and threshold cohorts per fit."""
    groups = np.split(np.arange(len(data)), 5)
    folds = []
    for i, test in enumerate(groups):
        calibration = groups[i - 1]
        train = np.delete(data, np.r_[test, calibration], axis=0)
        folds.append(compare(train, data[calibration], data[test], intervals=False))
    return {key: round(float(np.mean([row[key] for row in folds])), 6) for key in folds[0]}


def report() -> dict[str, object]:
    """Retain exploratory fixed-split and rotating-split results separately."""
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    train = _windows(visits.cohort(TRAIN), features)
    development_eer = development(train)
    calibration = _windows(visits.cohort(CALIBRATION), features)
    test = _windows(visits.cohort(HELD_OUT), features)
    return {
        "mode": "replay",
        "dataset": "OpenNeuro ds004148",
        "scope": "Exploratory. These participants were used in earlier comparisons.",
        "calibration_far_target": baseline.FAR_TARGET,
        "development_four_fold": development_eer,
        "measurements": compare(train, calibration, test, intervals=True),
        "five_fold_mean": rotation(np.concatenate([train, calibration, test])),
    }


if __name__ == "__main__":
    result = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print(f"Saved exploratory cross-month report to {OUTPUT.name}")
