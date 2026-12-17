"""Muse 2 replay with cross-day and spectral consistency checks. See ml/MUSE.md."""

from dataclasses import dataclass
from functools import cache

import numpy as np

from data import muse

from .encoder import Matrix, normalize
from .muse import AGREEMENT, MIN_CLEAN, Views, features

CUTOFF = 1.70
_SHARES = (1, 2, 1, 1, 1, 1, 1)
_MAX_ERROR = 1.05
_MIN_SMOOTH = 0.40
_MIN_EVIDENCE = 0.10


def _vector(fields: Views, coefficients: slice = slice(None)) -> Matrix:
    """Normalize each view separately after selecting cosine coefficients."""
    views: list[Matrix] = []
    for field, weight in zip(fields, _SHARES, strict=True):
        block = field.reshape(*field.shape[:-1], 12, -1)[..., coefficients, :]
        flat = block.reshape(*field.shape[:-1], -1)
        views.append(normalize(flat) * np.sqrt(weight))
    return normalize(np.concatenate(views, axis=-1))


def _filter(
    parts: Views, center: Views, scale: Views, reliability: Views
) -> tuple[Matrix, Views]:
    z = tuple((x - mu) / sd for x, mu, sd in zip(parts, center, scale, strict=True))
    weighted = tuple(np.clip(v, -3, 3) * w for v, w in zip(z, reliability, strict=True))
    return np.concatenate(z, axis=-1), weighted


def _ridge(rows: Matrix, ridge: float, power: float = 1.0) -> Matrix:
    """Map a signal into the regularized row span using the small Gram matrix."""
    w, basis = np.linalg.eigh(rows @ rows.T)
    return rows.T @ ((basis / (np.maximum(w, 0) + ridge) ** power) @ basis.T)


def _cosine(a: Matrix, b: Matrix) -> float:
    return float(normalize(a) @ normalize(b))


@dataclass(frozen=True, repr=False)
class _Scale:
    """Two independent slices of the spectra share the same ordering of paired rows."""

    paired: Matrix
    common: Matrix
    early: Matrix
    late: Matrix

    @classmethod
    def fit(cls, signals: Matrix) -> "_Scale":
        early, late = signals[::2], signals[1::2]
        rows = early + late
        return cls(_ridge(rows, 0.25), _ridge(normalize(rows), 0.1), early, late)


@dataclass(frozen=True, repr=False)
class ConsensusMuse:
    """A shared in-memory transform of the anonymous, paired development signals."""

    center: Views
    scale: Views
    reliability: Views
    basis: Matrix
    early: Matrix
    late: Matrix
    directions: Matrix
    analysis: Matrix
    smooth: _Scale
    detail: Matrix

    @classmethod
    def fit(cls, development: list[tuple[Matrix, Matrix]]) -> "ConsensusMuse":
        if len(development) < 3 or any(len(pair) != 2 for pair in development):
            raise ValueError("Insufficient development pairs")
        rows: list[Views] = []
        differences: list[Views] = []
        for pair in development:
            for epochs in pair:
                if len(epochs) < 2 * MIN_CLEAN:
                    raise ValueError("Insufficient development EEG")
                rows.append(features(epochs))
                # Estimate repeatability across equal-sized halves up to one odd epoch.
                half = len(epochs) // 2
                left, right = features(epochs[:half]), features(epochs[half:])
                differences.append(tuple(a - b for a, b in zip(left, right, strict=True)))

        parts = tuple(np.stack(values) for values in zip(*rows, strict=True))
        center = tuple(block.mean(axis=0) for block in parts)
        scale = tuple(np.maximum(block.std(axis=0), 1e-8) for block in parts)
        # Half the variance of a difference estimates the variance of one reading.
        weights = tuple(
            sd**0.1 / np.sqrt(1 + 0.5 * np.mean((np.stack(deltas) / sd) ** 2, axis=0))
            for deltas, sd in zip(zip(*differences, strict=True), scale, strict=True)
        )
        z, filtered = _filter(parts, center, scale, weights)
        _, singular, axes = np.linalg.svd(z, full_matrices=False)
        basis = axes[singular > singular[0] * 1e-10]
        full = _vector(filtered)
        early, late = full[::2], full[1::2]
        directions = normalize(early + late)
        smooth = _Scale.fit(_vector(filtered, slice(2)))
        detail = _vector(filtered, slice(2, None))
        return cls(
            center,
            scale,
            weights,
            basis,
            early,
            late,
            directions,
            _ridge(directions, 0.1, 1.4),
            smooth,
            _ridge(detail[::2] + detail[1::2], 0.25),
        )

    def _check(self, z: Matrix, fields: Views, x: Matrix, response: Matrix, count: int) -> None:
        residual = z - (z @ self.basis.T) @ self.basis
        # Sampling variance falls with more clean epochs. Retain a floor for day drift.
        error = np.sqrt(np.mean(residual**2) / (0.4 + 32 / count))
        if not error <= _MAX_ERROR:
            raise ValueError("Outside Muse signal support")
        if not _cosine(self.early @ x, self.late @ x) >= AGREEMENT:
            raise ValueError("Inconsistent Muse signal")

        low = _vector(fields, slice(2))
        high = _vector(fields, slice(2, None))
        direction = normalize(low @ self.smooth.common)
        # Require broad spectral support on both days before comparing fine structure.
        support = min(
            float(direction @ (self.smooth.early @ low)),
            float(direction @ (self.smooth.late @ low)),
        )
        alignment = _cosine(x, response @ self.directions)
        agreement = _cosine(low @ self.smooth.paired, high @ self.detail)
        evidence = alignment + 0.5 * agreement - 0.8 * error
        if not (support >= _MIN_SMOOTH and evidence >= _MIN_EVIDENCE):
            raise ValueError("Outside Muse signal support")

    def _encode(self, volts: Matrix, *, check: bool) -> Matrix:
        z, fields = _filter(features(volts), self.center, self.scale, self.reliability)
        x = _vector(fields)
        response = x @ self.analysis
        if check:
            self._check(z, fields, x, response, len(volts))
        # Suppress diffuse coefficients without selecting a class. Retain raw signal.
        return normalize((response * np.abs(response)) @ self.directions + 0.07 * x)

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return np.stack([self._encode(x, check=False) for x in reads])

    def probe(self, volts: Matrix) -> Matrix:
        return self._encode(volts, check=True)


@cache
def public_model() -> ConsensusMuse:
    return ConsensusMuse.fit(muse.development())
