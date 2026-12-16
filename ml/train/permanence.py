"""Learn which feature differences are common between visits for the same person."""

import numpy as np
from noha.encoder import Matrix
from noha.permanence import FEATURES, VisitMetric

RIDGE = 0.01


def fit(data: Matrix) -> VisitMetric:
    """Downweight directions dominated by intermittent noise or month-to-month drift."""
    if data.ndim != 4 or data.shape[1:] != (2, 15, FEATURES) or len(data) < 2:
        raise ValueError("Expected pairs of complete visits")
    if not np.isfinite(data).all():
        raise ValueError("Nonfinite training features")
    median = np.median(data, axis=(0, 1, 2))
    scale = 1.4826 * np.median(np.abs(data - median), axis=(0, 1, 2)) + 1e-5
    z = np.clip((data - median) / scale, -3, 3)
    visit_centers = np.median(z, axis=2)
    drift = visit_centers[:, 0] - visit_centers[:, 1]
    residual = z - visit_centers.mean(axis=1)[:, None, None, :]
    within = np.cov(residual.reshape(-1, FEATURES).T) + drift.T @ drift / len(data)
    values, axes = np.linalg.eigh(within + RIDGE * np.eye(FEATURES))
    whitening = (axes / np.sqrt(values)) @ axes.T
    return VisitMetric(median, scale, whitening)
