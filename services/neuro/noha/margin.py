"""One cross-day profile using nonnegative, development-fitted cosine weights."""

from dataclasses import dataclass

import numpy as np

from noha.encoder import Matrix, normalize
from noha.joint import DIMENSIONS as JOINT
from noha.longitudinal import DIMENSIONS as VIEW
from noha.longitudinal import SPATIAL
from noha.mixed import DIMENSIONS, MixedEncoder

CUTOFF = 0.8863755470893027
# Spatial (paired, open, closed), temporal (same), real and imaginary multitaper
# (paired, closed), then Hann shape and imaginary coherency (open, closed).
WEIGHTS = (
    0.12561907180384652,
    0.041427408856024035,
    0.0538268546767196,
    0.10920275229368015,
    0.0757611557550249,
    0.04415459775042101,
    0.10971725103134855,
    0.09233409492885224,
    0.08808323490206713,
    0.079742094740123,
    0.025201661361048025,
    0.06796488392182794,
    0.04714027332000317,
    0.03982466465901383,
)
_EXTRAS = np.cumsum([72, 72, 72, 72, 240, 240, 144])


def directions(mixed: Matrix) -> tuple[Matrix, ...]:
    """Undo the fixed mixed-v1 scale separately on each unit direction."""
    if mixed.ndim < 1 or mixed.shape[-1] != DIMENSIONS:
        raise ValueError("Expected a mixed-v1 embedding")
    joint = mixed[..., :JOINT].reshape(*mixed.shape[:-1], 3, VIEW)
    spatial = [joint[..., k, :SPATIAL] for k in range(3)]
    temporal = [joint[..., k, SPATIAL:] for k in range(3)]
    extras = np.split(mixed[..., JOINT:], _EXTRAS, axis=-1)
    return tuple(normalize(v) for v in (*spatial, *temporal, *extras))


@dataclass(frozen=True, repr=False)
class MarginEncoder:
    base: MixedEncoder

    def embed(self, paired: Matrix) -> Matrix:
        views = directions(self.base.embed(paired))
        return np.concatenate(
            [np.sqrt(w) * view for w, view in zip(WEIGHTS, views, strict=True)]
        )
