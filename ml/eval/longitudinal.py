"""Compare frozen four-channel fingerprints on a reused cross-month cohort."""

import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
from noha.encoder import DURATIONS, Matrix
from noha.longitudinal import MODES, SPATIAL, Mode
from noha.permanence import features as old_features

from ml.eval import baseline
from ml.eval.metric import BOOTSTRAPS, summarize
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN, _windows
from ml.train import longitudinal as study
from ml.train.permanence import fit as old_fit

OUTPUT = Path(__file__).parents[1] / "metrics" / "longitudinal.json"


def _cosines(scores: baseline.Trials) -> dict[str, float]:
    return {
        "genuine_mean_cosine": round(float(scores.genuine.mean()), 6),
        "impostor_mean_cosine": round(float(scores.impostor.mean()), 6),
    }


def development(x: Matrix) -> dict[str, float]:
    """Pooled four-fold development scores. Each fit excludes all visits of its probes."""
    groups: dict[str, list[baseline.Trials]] = {"spatial": [], "temporal": [], "fusion": []}
    for fold in np.split(np.arange(len(x)), 4):
        spatial, temporal = study.fit(np.delete(x, fold, axis=0))
        a = baseline.trials(spatial.project(x[fold, ..., :SPATIAL]), 5)
        b = baseline.trials(temporal.project(x[fold, ..., SPATIAL:]), 5)
        groups["spatial"].append(a)
        groups["temporal"].append(b)
        groups["fusion"].append(study.trials((spatial, temporal), x[fold], 20))
    row: dict[str, float] = {}
    for name, scores in groups.items():
        pooled = baseline.Trials(
            np.concatenate([s.genuine for s in scores]),
            np.concatenate([s.impostor for s in scores]),
        )
        row[name + "_eer"] = round(pooled.equal_error_rate(), 6)
        row.update({f"{name}_{k}": v for k, v in _cosines(pooled).items()})
    return row


def _measure(
    name: str,
    score: Callable[[int], baseline.Trials],
    thresholds: dict[int, float],
) -> dict[str, float]:
    n = len(HELD_OUT)
    draws = np.random.default_rng(0).integers(n, size=(BOOTSTRAPS, n))
    result: dict[str, float] = {}
    for seconds in DURATIONS:
        scores = score(seconds)
        row = summarize(scores, thresholds[seconds], draws) | _cosines(scores)
        result.update({f"{name}_{seconds}s_{k}": v for k, v in row.items()})
    return result


def _test(mode: Mode, model: study.LongitudinalEncoder, data: Matrix) -> dict[str, float]:
    x = study.extract(data, mode)
    return _measure(
        mode,
        lambda seconds: study.trials((model.spatial, model.temporal), x, seconds),
        model.thresholds,
    )


def report() -> dict[str, object]:
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    fitted = {}
    folds = {}
    for mode in MODES:
        x = study.extract(study.recordings(TRAIN, mode), mode)
        folds[mode] = development(x)
        fitted[mode] = study.fit(x)
    old = old_fit(_windows(study.recordings(TRAIN, "open"), old_features))
    models = {
        mode: study.calibrate(
            mode, fitted[mode], study.extract(study.recordings(CALIBRATION, mode), mode)
        )
        for mode in MODES
    }
    valid = old.project(_windows(study.recordings(CALIBRATION, "open"), old_features))
    cutoffs = {s: baseline.trials(valid, s // 4).cutoff() for s in DURATIONS}
    # The data used to fit all projections and cutoffs excludes the following participants.
    test = study.recordings(HELD_OUT, "open")
    reference = old.project(_windows(test, old_features))
    results = _measure(
        "visit_metric_open", lambda seconds: baseline.trials(reference, seconds // 4), cutoffs
    )
    for mode in MODES:
        data = test if mode == "open" else study.recordings(HELD_OUT, mode)
        results.update(_test(mode, models[mode], data))
    return {
        "mode": "replay",
        "dataset": "OpenNeuro ds004148",
        "scope": "Exploratory. Chronological cosine scores only, no quality filter or signer.",
        "model": "LongitudinalEncoder",
        "dimensions": study.DIMENSIONS,
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "held_out_subjects": len(HELD_OUT),
        "enrollment_seconds_per_condition": 60,
        "probe_seconds_per_condition": list(DURATIONS),
        "calibration_far_target": baseline.FAR_TARGET,
        "bootstrap_probe_samples": BOOTSTRAPS,
        "development_four_fold_20s": folds,
        "measurements": results,
    }


if __name__ == "__main__":
    result = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print(f"Saved aggregate cross-month comparison to {OUTPUT.name}")
