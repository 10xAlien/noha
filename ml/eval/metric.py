"""Compare the frozen metric and original baseline on identical cross-condition trials."""

import json
from collections.abc import Iterator
from pathlib import Path

import numpy as np
from noha.encoder import DURATIONS, Encoder, Matrix
from numpy.typing import NDArray

from ml.eval import baseline
from ml.train.metric import CALIBRATION, HELD_OUT, TRAIN, cohort

OUTPUT = Path(__file__).parents[1] / "metrics" / "metric.json"
BOOTSTRAPS = 1000


def summarize(
    scores: baseline.Trials, threshold: float, draws: NDArray[np.int64]
) -> dict[str, float]:
    """Bootstrap entire probe subjects, conditional on the fixed enrolled gallery."""
    result: dict[str, float] = {
        "genuine_trials": scores.genuine.size,
        "impostor_trials": scores.impostor.size,
    }
    eer_samples = np.array(
        [
            baseline.Trials(
                scores.genuine[indices], scores.impostor[indices]
            ).equal_error_rate()
            for indices in draws
        ]
    )
    false_accepts = (scores.impostor >= threshold).mean(axis=1)
    false_rejects = (scores.genuine < threshold).mean(axis=1)
    for name, estimate, estimates in (
        ("eer", scores.equal_error_rate(), eer_samples),
        ("far", false_accepts.mean(), false_accepts[draws].mean(axis=1)),
        ("frr", false_rejects.mean(), false_rejects[draws].mean(axis=1)),
    ):
        result[name] = round(float(estimate), 6)
        lower, upper = np.quantile(estimates, [0.025, 0.975])
        result[name + "_low"] = round(float(lower), 6)
        result[name + "_high"] = round(float(upper), 6)
    return result


def frozen_cohorts(
    model: Encoder, calibration: range, test: range
) -> Iterator[tuple[str, Matrix, int, float]]:
    """Calibrate both approaches on the same cohort before opening the evaluation recordings."""
    if set(calibration) & set(test) or set(TRAIN) & (set(calibration) | set(test)):
        raise ValueError("Overlapping subject partitions")

    def transform(samples: Matrix) -> Matrix:
        return np.concatenate((model.encode(samples), baseline.features(samples)), axis=1)

    validation = cohort(calibration, transform)
    width = model.projection.shape[1]
    reference = validation[:, 0, :, width:]
    center = reference.mean(axis=(0, 1))
    scale = np.maximum(reference.std(axis=(0, 1)), 1e-8)

    def representations(x: Matrix) -> dict[str, Matrix]:
        return {"metric": x[..., :width], "reference": (x[..., width:] - center) / scale}

    cutoffs: dict[tuple[str, int], float] = {}
    for name, x in representations(validation).items():
        for seconds in DURATIONS:
            threshold = baseline.trials(x, seconds // 4).cutoff()
            if name == "metric" and calibration == CALIBRATION:
                if not np.isclose(threshold, model.threshold(seconds), atol=1e-9, rtol=0):
                    raise ValueError("Model calibration differs. Run make train.")
                threshold = model.threshold(seconds)
            cutoffs[name, seconds] = threshold

    for name, x in representations(cohort(test, transform)).items():
        for seconds in DURATIONS:
            yield name, x, seconds, cutoffs[name, seconds]


def compare(model: Encoder, calibration: range, test: range) -> dict[str, float]:
    draws = np.random.default_rng(0).integers(len(test), size=(BOOTSTRAPS, len(test)))
    result: dict[str, float] = {}
    for name, x, seconds, cutoff in frozen_cohorts(model, calibration, test):
        scores = baseline.trials(x, seconds // 4)
        row = summarize(scores, cutoff, draws)
        for key, value in row.items():
            result[f"{name}_{seconds}s_{key}"] = value
    return result


def report() -> dict[str, object]:
    """Keep the historical pilot distinct from the independent test set."""
    model = Encoder.load()
    return {
        "mode": "replay",
        "model": "noha-metric-v1",
        "dataset": "PhysioNet EEGMMIDB 1.0.0",
        "scope": "Cross-condition verification only. Same visit, eyes open to eyes closed.",
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "held_out_subjects": len(HELD_OUT),
        "calibration_far_target": baseline.FAR_TARGET,
        "bootstrap_probe_samples": BOOTSTRAPS,
        "measurements": compare(model, CALIBRATION, HELD_OUT),
        "historical_pilot": compare(model, baseline.CALIBRATION, baseline.HELD_OUT),
    }


if __name__ == "__main__":
    result = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print(f"Saved aggregate EEGMMIDB comparison to {OUTPUT.name}")
