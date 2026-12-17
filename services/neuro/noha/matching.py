"""Local operating point for one 60 s enrollment and disjoint 20 s attempts."""

from typing import Protocol

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from numpy.typing import NDArray

from .encoder import SAMPLE_RATE as HZ
from .encoder import Matrix

ENROLL = 60
PROBE = 20
HOP = 2
# These correlated windows are one decision, never three independent trials.
CHECKS = (16, 18, PROBE)


class MatchingModel(Protocol):
    """A unit embedding and a calibrated threshold for each supported decision duration."""

    def embed(self, samples: Matrix) -> Matrix: ...

    def threshold(self, seconds: int) -> float: ...


def usable_channels(samples: Matrix) -> NDArray[np.bool_]:
    """Reject gross loss of contact and implausible amplitudes in volts.

    Conservative research heuristics only. Motion, facial muscle activity and
    sensor noise can still contribute to the embedding.
    """
    if samples.ndim != 2 or samples.shape[0] != 4 or samples.dtype.kind != "f":
        return np.zeros(4, dtype=bool)
    n = samples.shape[1]
    if n < HZ or n % HZ or not np.isfinite(samples).all():
        return np.zeros(4, dtype=bool)
    # Exclude impossible amplitudes before taking variances or differences.
    plausible = np.max(np.abs(samples), axis=1) < 1e-3
    if not plausible.all():
        samples = np.where(plausible[:, None], samples, 0)
    variation = samples.reshape(4, -1, HZ).std(axis=-1)
    changes = np.abs(np.diff(samples, axis=1))
    return (
        plausible
        & np.all((variation >= 1e-6) & (variation <= 250e-6), axis=1)
        & (np.max(changes, axis=1) <= 300e-6)
        & ~sliding_window_view(changes == 0, HZ // 10, axis=1).all(axis=-1).any(axis=1)
    )


def usable(samples: Matrix) -> bool:
    return bool(usable_channels(samples).all())


def step(model: MatchingModel, template: Matrix, probe: Matrix) -> bool:
    """Gate the latest 12 s, then also require the entire 20 s at the final hop."""
    if probe.shape[1] not in (n * HZ for n in CHECKS) or not usable(probe):
        return False
    try:
        if not float(model.embed(probe[:, -12 * HZ :]) @ template) >= model.threshold(12):
            return False
        return probe.shape[1] != PROBE * HZ or bool(
            (model.embed(probe) @ template) >= model.threshold(PROBE)
        )
    except (ValueError, np.linalg.LinAlgError):
        return False


def matches(model: MatchingModel, template: Matrix, probe: Matrix) -> bool:
    """Reproduce the streaming decision on a complete probe for offline evaluation."""
    return probe.shape == (4, PROBE * HZ) and all(
        step(model, template, probe[:, : n * HZ]) for n in CHECKS
    )
