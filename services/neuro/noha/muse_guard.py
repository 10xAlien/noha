"""Reject out-of-distribution signals before the frozen Muse 2 projection is normalized."""

from dataclasses import dataclass
from functools import cache

import numpy as np

from data import muse

from .encoder import Matrix
from .muse import (
    MuseEncoder,
    _vector,  # pyright: ignore[reportPrivateUsage]
    features,
)

MAX_RESIDUAL = 1.05
MIN_SUPPORT = 0.40


@dataclass(frozen=True, repr=False)
class GuardedMuse:
    encoder: MuseEncoder
    basis: Matrix

    @classmethod
    def fit(cls, development: list[tuple[Matrix, Matrix]]) -> "GuardedMuse":
        encoder = MuseEncoder.fit(development)
        # The two sets of development visits define a shared spectral subspace.
        center, scale = np.concatenate(encoder.center), np.concatenate(encoder.scale)
        rows = np.stack(
            [
                (np.concatenate(features(x)) - center) / scale
                for pair in development
                for x in pair
            ]
        )
        _, weights, directions = np.linalg.svd(rows, full_matrices=False)
        return cls(encoder, directions[weights > weights[0] * 1e-10])

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return self.encoder.enroll(reads)

    def probe(self, volts: Matrix) -> Matrix:
        model = self.encoder
        views = features(volts)
        # Check unexplained energy before clipping. Projection alone hides outliers.
        z = (np.concatenate(views) - np.concatenate(model.center)) / np.concatenate(model.scale)
        residual = z - (z @ self.basis.T) @ self.basis
        if not np.sqrt(np.mean(residual**2)) <= MAX_RESIDUAL:
            raise ValueError("Outside Muse signal support")
        # A tiny projected response also becomes unit length after normalization.
        x = _vector(views, model.center, model.scale)
        if not np.linalg.norm(x @ model.projection) >= MIN_SUPPORT:
            raise ValueError("Outside Muse signal support")
        return model.probe(volts)


@cache
def public_model() -> GuardedMuse:
    return GuardedMuse.fit(muse.development())
