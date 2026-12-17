"""Two-resolution cohort encoder for the local public Muse 2 replay."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from . import muse_portable as pair
from . import muse_v4_2
from .encoder import Matrix, normalize
from .muse import Views, features

CUTOFF = 1.96
MIN_CLEAN = pair.MIN_CLEAN


@dataclass(frozen=True, repr=False)
class OneDayMuse:
    spatial: muse_v4_2.OneDayMuse
    first: Matrix
    second: Matrix
    repeatability: Matrix

    @classmethod
    def fit(cls, readings: list[tuple[Matrix, Matrix]]) -> "OneDayMuse":
        a = np.stack([pair.transform(x) for x, _ in readings])
        b = np.stack([pair.transform(x) for _, x in readings])
        return cls(muse_v4_2.OneDayMuse.fit(readings), a, b, pair.slope(a, a, b))

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return self.spatial.enroll(reads)

    def _evidence(self, q: Matrix) -> NDArray[np.bool_]:
        """Constrain shifted readings by their own repeatability at enrollment."""
        mid = (self.first + self.second) * 0.5

        def cosine(start: int, end: int) -> Matrix:
            return normalize(mid[:, start:end]) @ normalize(q[start:end])

        # A repeatable band profile can shift in absolute power. Require
        # agreement of both coarse and fine phase and a bounded log-spectrum error.
        stable = (
            (self.repeatability <= 0.03)
            & (cosine(100, 140) >= 0.9)
            & (cosine(140, 212) >= 0.1)
            & (cosine(212, 284) >= 0.6)
            & (np.linalg.norm(mid[:, :100] - q[:100], axis=1) <= 2.0)
        )
        return pair.matches(self.first, self.second, q) | stable

    def combine(self, views: Views, count: int, q: Matrix) -> Matrix:
        support = self._evidence(q)
        if np.count_nonzero(support) != 1:
            raise ValueError("Outside Muse signal support")
        raw = self.spatial._encode_blocks(views, count, check=False)  # pyright: ignore[reportPrivateUsage]
        directions = self.spatial.calibration.directions
        agreement = directions @ raw
        spectral, _ = pair.scores(self.first, self.second, q)
        # The two estimators must point to the same leading direction. Keep
        # the probe residual and the continuous responses of all directions.
        best = int(agreement.argmax())
        if not (support[best] and agreement[best] >= 0.60 and spectral.argmax() == best):
            raise ValueError("Outside Muse signal support")
        weights = np.exp(24 * (spectral - spectral.max())) * np.maximum(agreement, 0) ** 2
        return normalize(weights @ directions + 0.30 * raw)

    def probe(self, volts: Matrix) -> Matrix:
        if len(volts) < MIN_CLEAN:
            raise ValueError("Insufficient clean Muse EEG")
        views = features(volts)
        try:
            return self.spatial._encode_blocks(views, len(volts))  # pyright: ignore[reportPrivateUsage]
        except ValueError as error:
            if str(error) != "Outside Muse signal support":
                raise
        return self.combine(views, len(volts), pair.transform(volts))
