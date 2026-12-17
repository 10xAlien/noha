"""Fit the fixed cross-visit projection and calibrate separate cosine cutoffs."""

import numpy as np
from noha.encoder import DURATIONS, Matrix
from noha.longitudinal import (
    DIMENSIONS,
    MODES,
    SPATIAL,
    LongitudinalEncoder,
    Mode,
    Projection,
    features,
)

from data import visits
from ml.eval import baseline
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN

RIDGE = 0.25
type Branches = tuple[Projection, Projection]


def recordings(subjects: range, mode: Mode) -> Matrix:
    """Load paired visits. The combined mode keeps a separate condition axis."""
    if mode not in MODES:
        raise ValueError("Unknown recording condition")
    if mode == "both":
        return np.stack((visits.cohort(subjects), visits.cohort(subjects, closed=True)), axis=2)
    return visits.cohort(subjects, closed=mode == "closed")


def extract(data: Matrix, mode: Mode) -> Matrix:
    """The training and reference evaluation protocol use one minute per condition."""
    shape = (2, 2, 4, 9600) if mode == "both" else (2, 4, 9600)
    if data.shape[1:] != shape or len(data) < 2:
        raise ValueError("Expected paired one-minute visits for each participant")
    return np.asarray([[features(session, mode) for session in pair] for pair in data])


def _fit(x: Matrix) -> Projection:
    median = np.median(x, axis=(0, 1, 2))
    scale = 1.4826 * np.median(np.abs(x - median), axis=(0, 1, 2)) + 1e-6
    z = np.clip((x - median) / scale, -3, 3)
    center = z.mean(axis=(0, 1, 2))
    z -= center
    means = z.mean(axis=2)
    drift = means[:, 0] - means[:, 1]
    residuals = z - means.mean(axis=1)[:, None, None, :]
    width = x.shape[-1]
    within = np.cov(residuals.reshape(-1, width).T) + drift.T @ drift / len(x)
    vals, axes = np.linalg.eigh(within + RIDGE * np.eye(width))
    return Projection(median, scale, center, (axes / np.sqrt(vals)) @ axes.T)


def fit(x: Matrix) -> Branches:
    if x.shape[1:] != (2, 15, DIMENSIONS) or len(x) < 2 or not np.isfinite(x).all():
        raise ValueError("Expected finite features for pairs of complete visits")
    return _fit(x[..., :SPATIAL]), _fit(x[..., SPATIAL:])


def trials(branches: Branches, x: Matrix, seconds: int) -> baseline.Trials:
    """Averaging the two branch cosines equals a dot product of pooled embeddings."""
    if seconds not in DURATIONS:
        raise ValueError("Unsupported verification duration")
    spatial, temporal = branches
    a = baseline.trials(spatial.project(x[..., :SPATIAL]), seconds // 4)
    b = baseline.trials(temporal.project(x[..., SPATIAL:]), seconds // 4)
    return baseline.Trials((a.genuine + b.genuine) / 2, (a.impostor + b.impostor) / 2)


def calibrate(mode: Mode, branches: Branches, x: Matrix) -> LongitudinalEncoder:
    cutoffs = {s: trials(branches, x, s).cutoff() for s in DURATIONS}
    return LongitudinalEncoder(mode, *branches, cutoffs)


def train(mode: Mode) -> LongitudinalEncoder:
    """Rebuild in memory from participants 01–32 and calibrate on 33–44."""
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    branches = fit(extract(recordings(TRAIN, mode), mode))
    return calibrate(mode, branches, extract(recordings(CALIBRATION, mode), mode))
