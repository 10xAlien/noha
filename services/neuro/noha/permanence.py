"""Offline cross-month experiment. Kept separate from the replay authentication model."""

from dataclasses import dataclass

import numpy as np

from .encoder import Matrix, log_covariances, normalize

EDGES = (2, 4, 8, 10, 12, 16, 20, 25, 30, 40)
FEATURES = (len(EDGES) - 1) * 10


def features(samples: Matrix) -> Matrix:
    """Remove linear frame drift and retain finer spectral detail around the alpha peak."""
    return log_covariances(samples, EDGES, detrend=True)


@dataclass(frozen=True, repr=False)
class VisitMetric:
    """In-memory cohort statistics only. Rows of the output have unit norm."""

    median: Matrix
    scale: Matrix
    whitening: Matrix

    def project(self, x: Matrix) -> Matrix:
        """Limit the influence of extreme windows before within-subject whitening."""
        z = np.clip((x - self.median) / self.scale, -3, 3)
        return normalize(z @ self.whitening)
