"""Evaluate three frozen lab-cap protocols without saving features or templates."""

import json
from pathlib import Path

import numpy as np
from noha.cap import DURATIONS, FEATURES, CapEncoder, Mode
from noha.encoder import Matrix

from ml.eval import baseline
from ml.eval.metric import BOOTSTRAPS, summarize
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train.cap import MODES, calibrate, conditions, fit, load_features, project

OUTPUT = Path(__file__).parents[1] / "metrics" / "cap.json"


def _data(subjects: range) -> dict[bool, Matrix]:
    return {c: load_features(subjects, closed=c) for c in (False, True)}


def _streams(data: dict[bool, Matrix], mode: Mode) -> tuple[Matrix, ...]:
    return tuple(data[c] for c in conditions(mode))


def development(data: dict[bool, Matrix]) -> dict[str, dict[str, float]]:
    """Compare within-fold identities only. Pooled thresholds are descriptive."""
    if any(len(x) != len(TRAIN) for x in data.values()):
        raise ValueError("Development requires the 32 training participants")
    indices = np.arange(len(TRAIN))
    folds: dict[Mode, list[Matrix]] = {mode: [] for mode in MODES}
    for test in np.split(indices, 4):
        learn = ~np.isin(indices, test)
        metrics = {c: fit(x[learn]) for c, x in data.items()}
        for mode in MODES:
            streams = conditions(mode)
            folds[mode].append(
                project(
                    tuple(metrics[c] for c in streams), tuple(data[c][test] for c in streams)
                )
            )
    rows: dict[str, dict[str, float]] = {}
    for mode, blocks in folds.items():
        for seconds in DURATIONS:
            trials = [baseline.trials(x, seconds // 20) for x in blocks]
            pooled = baseline.Trials(
                np.concatenate([x.genuine for x in trials]),
                np.concatenate([x.impostor for x in trials]),
            )
            rows[f"{mode}_{seconds}s"] = {
                "eer": round(pooled.equal_error_rate(), 6),
                "frr_at_pooled_cutoff": round(
                    float((pooled.genuine < pooled.cutoff()).mean()), 6
                ),
                "genuine_median": round(float(np.median(pooled.genuine)), 6),
                "impostor_p99": round(float(np.quantile(pooled.impostor, 0.99)), 6),
            }
    return rows


def report() -> dict[str, object]:
    """Select no models or parameters using calibration or evaluation outcomes."""
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Invalid cap protocol split")
    training = _data(TRAIN)
    dev = development(training)
    metrics = {c: fit(x) for c, x in training.items()}
    validation = _data(CALIBRATION)
    models: dict[Mode, CapEncoder] = {}
    for mode in MODES:
        models[mode] = calibrate(
            mode, tuple(metrics[c] for c in conditions(mode)), _streams(validation, mode)
        )

    test = _data(HELD_OUT)
    n = len(HELD_OUT)
    draws = np.random.default_rng(0).integers(n, size=(BOOTSTRAPS, n))
    rows = {}
    for mode, model in models.items():
        valid = project(model.metrics, _streams(validation, mode))
        blocks = project(model.metrics, _streams(test, mode))
        for seconds in DURATIONS:
            cutoff = model.threshold(seconds)
            scores = baseline.trials(blocks, seconds // 20)
            calibration = baseline.trials(valid, seconds // 20)
            rows[f"{mode}_{seconds}s"] = {
                **summarize(scores, cutoff, draws),
                "threshold": round(cutoff, 10),
                "calibration_far": round(float((calibration.impostor >= cutoff).mean()), 6),
                "false_rejects": int((scores.genuine < cutoff).sum()),
                "false_accepts": int((scores.impostor >= cutoff).sum()),
                "genuine_median": round(float(np.median(scores.genuine)), 6),
                "impostor_median": round(float(np.median(scores.impostor)), 6),
                "impostor_p99": round(float(np.quantile(scores.impostor, 0.99)), 6),
            }
    return {
        "dataset": "OpenNeuro ds004148",
        "mode": "laboratory replay, sessions 1 and 3",
        "scope": "Reused cohort. No live authentication, liveness or key recovery.",
        "channels": 61,
        "features_per_condition": FEATURES,
        "enrollment_seconds_per_condition": 60,
        "probe_seconds_per_condition": list(DURATIONS),
        "paired_conditions": ["open", "closed"],
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "held_out_subjects": n,
        "calibration_far_target": baseline.FAR_TARGET,
        "bootstrap_probe_samples": BOOTSTRAPS,
        "development_four_folds": dev,
        "measurements": rows,
    }


if __name__ == "__main__":
    results = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print(f"Saved aggregate cap verification metrics to {OUTPUT.name}")
