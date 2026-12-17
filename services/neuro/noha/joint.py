"""A single research embedding for paired four-channel recordings across visits."""

from dataclasses import dataclass

import numpy as np

from .encoder import Matrix, normalize
from .longitudinal import DIMENSIONS as VIEW_DIMENSIONS
from .longitudinal import SPATIAL, Projection, features

DIMENSIONS = 3 * VIEW_DIMENSIONS


@dataclass(frozen=True, repr=False)
class View:
    """Pool each branch before assigning its share of cosine similarity."""

    spatial: Projection
    temporal: Projection

    def pool(self, x: Matrix) -> Matrix:
        spatial = normalize(self.spatial.project(x[..., :SPATIAL]).mean(axis=-2))
        temporal = normalize(self.temporal.project(x[..., SPATIAL:]).mean(axis=-2))
        return np.concatenate((np.sqrt(0.75) * spatial, np.sqrt(0.25) * temporal), axis=-1)


@dataclass(frozen=True, repr=False)
class JointEncoder:
    """In-memory projections only. No thresholds, templates or individual identifiers."""

    paired: View
    opened: View
    closed: View

    def pool(self, opened: Matrix, closed: Matrix) -> Matrix:
        """Square-root weights make the dot product a weighted sum of view cosines."""
        if (
            opened.shape != closed.shape
            or opened.ndim < 2
            or opened.shape[-1] != VIEW_DIMENSIONS
        ):
            raise ValueError("Expected matching feature windows from both conditions")
        return np.concatenate(
            (
                np.sqrt(0.5) * self.paired.pool(0.4 * opened + 0.6 * closed),
                np.sqrt(0.2) * self.opened.pool(opened),
                np.sqrt(0.3) * self.closed.pool(closed),
            ),
            axis=-1,
        )

    def embed(self, paired: Matrix) -> Matrix:
        """Encode equal-length eyes-open then eyes-closed recordings in volts at 160 Hz."""
        if paired.ndim != 3 or paired.shape[:2] != (2, 4):
            raise ValueError("Expected paired eyes-open and eyes-closed four-channel data")
        return self.pool(features(paired[0], "open"), features(paired[1], "closed"))
