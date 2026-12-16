"""Train on paired eyes-open/closed recordings, then calibrate on unseen subjects."""

import json
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from noha.encoder import (
    DIMENSIONS,
    DURATIONS,
    FEATURES,
    MODEL,
    SAMPLE_RATE,
    Encoder,
    Matrix,
    spectral_features,
)
from scipy.linalg import eigh

from data.eegmmidb import load_replay, prepare
from ml.eval.baseline import trials

TRAIN = range(15, 47)
CALIBRATION = range(47, 59)
HELD_OUT = range(59, 75)


def cohort(subjects: range, transform: Callable[[Matrix], Matrix]) -> Matrix:
    """Rebuild only verified public inputs and keep each participant's runs paired."""
    rows: list[list[Matrix]] = []
    for subject in subjects:
        pair: list[Matrix] = []
        for run in (1, 2):
            prepare(subject, run)
            samples = load_replay(subject=subject, run=run)[:, : 60 * SAMPLE_RATE]
            if samples.shape != (4, 60 * SAMPLE_RATE):
                raise ValueError(
                    f"Incomplete EEGMMIDB baseline for subject {subject}, run {run}"
                )
            pair.append(transform(samples))
        rows.append(pair)
    return np.asarray(rows)


def fit(x: Matrix) -> tuple[Matrix, Matrix]:
    """Favor shared variation across conditions over within-subject drift and noise."""
    if x.ndim != 4 or x.shape[1:] != (2, 15, FEATURES) or len(x) <= DIMENSIONS:
        raise ValueError("Expected paired training runs with fifteen windows per condition")
    center = x.mean(axis=(0, 1, 2))
    scale = x.std(axis=(0, 1, 2))
    if not np.isfinite(x).all() or np.any(scale <= 0):
        raise ValueError("Invalid training data")
    z = (x - center) / scale
    opened, closed = np.moveaxis(z.mean(axis=2), 1, 0)
    shared = (opened.T @ closed + closed.T @ opened) / (2 * len(z))
    drift = opened - closed
    residuals = z - z.mean(axis=(1, 2), keepdims=True)
    within = np.cov(residuals.reshape(-1, FEATURES).T) + drift.T @ drift / len(z)
    _, axes = eigh(shared, within + 0.05 * np.eye(FEATURES))
    projection = axes[:, -DIMENSIONS:] / scale[:, None]
    # Eigenvectors have arbitrary sign. Fix the largest loading positive for export.
    peaks = np.argmax(np.abs(projection), axis=0)
    projection *= np.sign(projection[peaks, np.arange(DIMENSIONS)])
    return center.round(10), projection.round(10)


def train(path: Path = MODEL) -> Encoder:
    """Fit signal statistics only on training identities and thresholds only on calibration."""
    groups = (range(1, 15), TRAIN, CALIBRATION, HELD_OUT)
    if len(set().union(*groups)) != sum(map(len, groups)):
        raise ValueError("Overlapping subject partitions")
    center, projection = fit(cohort(TRAIN, spectral_features))
    validation = (cohort(CALIBRATION, spectral_features) - center) @ projection
    thresholds = {str(s): trials(validation, s // 4).cutoff() for s in DURATIONS}
    bundle = {
        "version": "noha-metric-v1",
        "center": center.tolist(),
        "projection": projection.tolist(),
        "thresholds": thresholds,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as work:
        candidate = Path(work) / path.name
        candidate.write_text(json.dumps(bundle, allow_nan=False, separators=(",", ":")) + "\n")
        model = Encoder.load(candidate)
        candidate.replace(path)
        return model


if __name__ == "__main__":
    train()
    print(f"Saved shared EEG projection and calibration thresholds to {MODEL.name}")
