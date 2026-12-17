"""Additional rejection check for the fixed UNIVERSE replay."""

import numpy as np

from . import muse_v6 as base
from .encoder import Matrix
from .muse_v6 import _spectra  # pyright: ignore[reportPrivateUsage]

CUTOFF = base.CUTOFF
MIN_CLEAN = base.MIN_CLEAN


def supported(spectral: Matrix) -> bool:
    """A high absolute spectrum response or a clear lead must back the original decision."""
    runner, peak = np.partition(spectral, -2)[-2:]
    return bool(np.isfinite(spectral).all() and (peak >= 0.35 or peak - runner >= 0.20))


class OneDayMuse(base.OneDayMuse):
    def encode(
        self, row: base.Reading, *, enrollment: bool = False, individual: bool = False
    ) -> Matrix:
        vector = super().encode(row, enrollment=enrollment, individual=individual)
        if not enrollment:
            z = _spectra(
                (row.spectrum - self.center.spectrum) / self.scale.spectrum, self.weights
            )
            # The base gate has already required this same spectrum leader.
            if not supported(z @ self.spectrum_map):
                raise ValueError("Outside Muse signal support")
        return vector
