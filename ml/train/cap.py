"""Fit and calibrate the exploratory OpenNeuro lab-cap model in memory."""

import numpy as np
from noha.cap import DURATIONS, FEATURES, CapEncoder, CapMetric, Mode, features
from noha.encoder import Matrix, normalize

from data import visits
from ml.eval import baseline
from ml.eval.visits import CALIBRATION, TRAIN

RIDGE = 3.0
MODES: tuple[Mode, ...] = ("open", "closed", "paired")


def load_features(subjects: range, *, closed: bool) -> Matrix:
    """Reduce each recording before loading the next. No identities enter the feature vector."""
    return np.asarray(
        [
            [features(visits.load(s, v, full=True, closed=closed)) for v in (1, 3)]
            for s in subjects
        ]
    )


def fit(data: Matrix) -> CapMetric:
    """Fit a regularized inverse square root of the within-person residual covariance."""
    if data.ndim != 4 or data.shape[1:] != (2, 3, FEATURES) or len(data) < 2:
        raise ValueError("Expected paired visits with three blocks each")
    if not np.isfinite(data).all():
        raise ValueError("Nonfinite training data")
    center = np.median(data, axis=(0, 1, 2))
    scale = np.maximum(1e-6, 1.4826 * np.median(np.abs(data - center), axis=(0, 1, 2)))
    z = np.clip((data - center) / scale, -3, 3)
    rows = (z - z.mean(axis=(1, 2), keepdims=True)).reshape(-1, FEATURES)
    rows /= np.sqrt(len(rows))
    values, axes = np.linalg.eigh(rows @ rows.T)
    keep = values > 1e-8
    eigenvalues = values[keep]
    directions = (axes[:, keep].T / np.sqrt(eigenvalues)[:, None]) @ rows
    # I - C.T @ C equals sqrt(ridge) times the regularized whitening matrix.
    weights = np.sqrt(1 - np.sqrt(RIDGE / (RIDGE + eigenvalues)))
    return CapMetric(center, scale, weights[:, None] * directions)


def project(metrics: tuple[CapMetric, ...], data: tuple[Matrix, ...]) -> Matrix:
    """Unit-normalize each condition separately before pooling corresponding blocks."""
    blocks = [metric.project(x) for metric, x in zip(metrics, data, strict=True)]
    return normalize(np.concatenate(blocks, axis=-1))


def calibrate(
    mode: Mode, metrics: tuple[CapMetric, ...], data: tuple[Matrix, ...]
) -> CapEncoder:
    """Freeze a separate 1% empirical FAR cutoff for each probe duration."""
    blocks = project(metrics, data)
    thresholds = {s: baseline.trials(blocks, s // 20).cutoff() for s in DURATIONS}
    return CapEncoder(mode, metrics, thresholds)


def conditions(mode: Mode) -> tuple[bool, ...]:
    if mode not in MODES:
        raise ValueError("Unsupported lab cap mode")
    return (False, True) if mode == "paired" else (mode == "closed",)


def train(mode: Mode = "open") -> CapEncoder:
    """Load the fixed development and calibration groups only."""
    streams = conditions(mode)
    metrics = tuple(fit(load_features(TRAIN, closed=closed)) for closed in streams)
    calibration = tuple(load_features(CALIBRATION, closed=closed) for closed in streams)
    return calibrate(mode, metrics, calibration)
