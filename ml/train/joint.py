"""Rebuild the paired encoder from only the 32 development participants."""

import numpy as np
from noha.encoder import Matrix
from noha.joint import JointEncoder, View
from noha.longitudinal import DIMENSIONS, SPATIAL, Projection

from ml.eval.visits import TRAIN
from ml.train.longitudinal import RIDGE, extract, recordings


def development_features() -> tuple[Matrix, Matrix]:
    if TRAIN != range(1, 33):
        raise ValueError("Joint training requires participants 01–32 only")
    data = recordings(TRAIN, "both")
    return extract(data[:, :, 0], "open"), extract(data[:, :, 1], "closed")


def _fit_branch(x: Matrix) -> Projection:
    """Whiten both within-person variation and part of between-person covariance."""
    median = np.median(x, axis=(0, 1, 2))
    scale = 1.4826 * np.median(np.abs(x - median), axis=(0, 1, 2)) + 1e-6
    z = np.clip((x - median) / scale, -3, 3)
    center = z.mean(axis=(0, 1, 2))
    z -= center
    means = z.mean(axis=2)
    drift = means[:, 0] - means[:, 1]
    centers = means.mean(axis=1)
    residuals = z - centers[:, None, None, :]
    width = x.shape[-1]
    within = np.cov(residuals.reshape(-1, width).T) + drift.T @ drift / len(x)
    between = np.cov(centers.T)
    vals, axes = np.linalg.eigh(within + 0.5 * between + RIDGE * np.eye(width))
    return Projection(median, scale, center, (axes / np.sqrt(vals)) @ axes.T)


def _fit_view(x: Matrix) -> View:
    return View(_fit_branch(x[..., :SPATIAL]), _fit_branch(x[..., SPATIAL:]))


def fit(opened: Matrix, closed: Matrix) -> JointEncoder:
    if (
        opened.shape != closed.shape
        or opened.shape[1:] != (2, 15, DIMENSIONS)
        or len(opened) < 2
        or not np.isfinite(opened).all()
        or not np.isfinite(closed).all()
    ):
        raise ValueError("Expected finite paired feature windows from two visits")
    return JointEncoder(
        _fit_view(0.4 * opened + 0.6 * closed), _fit_view(opened), _fit_view(closed)
    )


def train() -> JointEncoder:
    """Fit only shared signal transforms. No verification thresholds are estimated."""
    return fit(*development_features())
