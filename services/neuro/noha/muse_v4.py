"""One-date Muse 2 calibration. The encoder receives only native clean EEG."""

from dataclasses import dataclass
from functools import cache

import numpy as np

from data import muse_capture

from .encoder import Matrix, normalize
from .muse import Views, features
from .muse_consensus import _cosine, _filter, _ridge, _vector  # pyright: ignore[reportPrivateUsage]

CUTOFF = 1.85
MIN_CLEAN = 2 * muse_capture.MIN_CLEAN
_MAX_ERROR = 1.15
_MIN_SUPPORT = 0.80

# Upper triangle of a 4 x 4 log spectrum in the first (constant) cosine term.
_SPATIAL_DIAGONAL = [0, 4, 7, 9]


def _phase(fields: Views) -> Matrix:
    """Average reconstructed imaginary log spectra between 15 and 40 Hz."""
    coefficients = fields[4].reshape(*fields[4].shape[:-1], 12, 6)
    bins = np.arange(13, 38) + 0.5  # The first retained 1 Hz bin starts at 2 Hz.
    basis = np.cos(np.pi / 38 * np.outer(bins, np.arange(12))) * np.sqrt(2 / 38)
    basis[:, 0] /= np.sqrt(2)
    return basis.mean(axis=0) @ coefficients


@dataclass(frozen=True, repr=False)
class OneDayMuse:
    center: Views
    scale: Views
    weights: Views
    basis: Matrix
    directions: Matrix
    analysis: Matrix
    broad: Matrix
    fine: Matrix
    phase_center: Matrix
    phase_scale: Matrix
    phase_directions: Matrix

    @classmethod
    def fit(cls, readings: list[tuple[Matrix, Matrix]]) -> "OneDayMuse":
        """One disjoint pair per wearer, all recorded on that wearer's enrollment date."""
        if len(readings) < 3:
            raise ValueError("Insufficient development readings")
        rows: list[Views] = []
        deltas: list[Views] = []
        for a, b in readings:
            if min(len(a), len(b)) < MIN_CLEAN:
                raise ValueError("Insufficient clean Muse EEG")
            first, second = features(a), features(b)
            deltas.append(tuple(x - y for x, y in zip(first, second, strict=True)))
            rows.append(features(np.concatenate((a, b))))
        blocks = tuple(np.stack(values) for values in zip(*rows, strict=True))
        center = tuple(x.mean(axis=0) for x in blocks)
        scale = tuple(np.maximum(x.std(axis=0), 1e-8) for x in blocks)
        weights = tuple(
            sd**0.1 / np.sqrt(1 + 0.5 * np.mean((np.stack(diff) / sd) ** 2, axis=0))
            for diff, sd in zip(zip(*deltas, strict=True), scale, strict=True)
        )
        z, fields = _filter(blocks, center, scale, weights)
        _, singular, axes = np.linalg.svd(z, full_matrices=False)
        if not singular[0] > 1e-8:
            raise ValueError("Insufficient variation in Muse readings")
        basis = axes[singular > singular[0] * 1e-10]
        directions = _vector(fields)
        phase = _phase(blocks)
        mean = phase.mean(axis=0)
        std = np.maximum(phase.std(axis=0), 1e-8)
        return cls(
            center,
            scale,
            weights,
            basis,
            directions,
            _ridge(directions, 0.1, 1.4),
            _ridge(_vector(fields, slice(2)), 0.1),
            _ridge(_vector(fields, slice(2, None)), 0.1),
            mean,
            std,
            normalize(np.clip((phase - mean) / std, -3, 3)),
        )

    def _encode(self, volts: Matrix, *, check: bool) -> Matrix:
        if len(volts) < MIN_CLEAN:
            raise ValueError("Insufficient clean Muse EEG")
        blocks = features(volts)
        z, fields = _filter(blocks, self.center, self.scale, self.weights)
        x = _vector(fields)
        response = x @ self.analysis
        if check:
            residual = z - (z @ self.basis.T) @ self.basis
            noise = np.sqrt(0.4 + 32 / len(volts))
            error = np.sqrt(np.mean(residual**2)) / noise
            alignment = _cosine(x, response @ self.directions)
            agreement = _cosine(
                _vector(fields, slice(2)) @ self.broad,
                _vector(fields, slice(2, None)) @ self.fine,
            )
            # A broad/fine match needs distinct spatial power or consistent phase.
            phase = np.clip((_phase(blocks) - self.phase_center) / self.phase_scale, -3, 3)
            lag = _cosine(phase, response @ self.phase_directions)
            spread = np.sqrt(np.mean(z[_SPATIAL_DIAGONAL] ** 2)) / noise
            support = spread + 0.25 * lag + 0.5 * alignment
            if not (
                error <= _MAX_ERROR
                and alignment + 0.5 * agreement >= 0.8 * error
                and support >= _MIN_SUPPORT
            ):
                raise ValueError("Outside Muse signal support")
        return normalize((response * np.abs(response)) @ self.directions + 0.07 * x)

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return np.stack([self._encode(x, check=False) for x in reads])

    def probe(self, volts: Matrix) -> Matrix:
        return self._encode(volts, check=True)


@cache
def public_model() -> OneDayMuse:
    """Read visit 2 only, including when constructing the shared reference span."""
    return OneDayMuse.fit([muse_capture.load(i, 2) for i in range(1, 13)])
