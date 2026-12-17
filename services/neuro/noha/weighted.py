"""Reliability-weighted variant of the paired, two-minute day-one profile."""

from dataclasses import dataclass

import numpy as np

from noha.crossday import EPOCHS, MIN_CLEAN
from noha.encoder import WINDOW, Matrix, normalize
from noha.extended import ExtendedEncoder

# ds004148, participants 33–44 only. In each of three fresh helper draws,
# allow two other-person strengths above threshold. Round the highest
# third-largest usable strength (0.855257527254089) up to a hundredth.
CUTOFF = 0.86


@dataclass(frozen=True, repr=False)
class WeightedEncoder(ExtendedEncoder):
    def _pool(self, values: Matrix, *, enrollment: bool) -> Matrix:
        """Downweight flat coordinates and compress extreme enrollment components."""
        k = int(len(values) * 0.16) if enrollment else 0
        kept = np.sort(values, axis=0)[k : len(values) - k] if enrollment else values
        center = kept.mean(axis=0)
        spread = np.std(values, axis=0) * np.sqrt(values.shape[1])
        unit = normalize(center * np.sqrt(np.maximum(spread, 0.2)))
        if enrollment:
            return normalize(np.sign(unit) * np.abs(unit) ** 0.6)
        return unit

    def embed(self, paired: Matrix) -> Matrix:
        """Take only the clean four-second intervals from one return reading."""
        if not MIN_CLEAN * WINDOW <= paired.shape[-1] <= EPOCHS * WINDOW:
            raise ValueError("Expected a single clean return reading")
        return self._transform(paired, enrollment=False)
