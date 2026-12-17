"""HEROIC Muse 2 replay. Fit a shared metric on development days only."""

from dataclasses import dataclass
from functools import cache
from typing import cast

import numpy as np
from numpy.typing import NDArray
from scipy.signal.windows import dpss  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

from data import muse

from .encoder import Matrix, normalize

MIN_CLEAN = 12
CUTOFF = 1.55
AGREEMENT = 0.40
_SHARES = (1, 2, 1, 1, 1, 1, 1)
WIDTH = 12 * (10 + 10 + 6 + 6 + 6 + 4 + 6)
_TIME = np.linspace(-1, 1, muse.SAMPLES)
_PAIRS = np.triu_indices(4, 1)
_UPPER = np.triu_indices(4)
type Spectrum = NDArray[np.complex128]
type Views = tuple[Matrix, ...]


@cache
def _tapers() -> Matrix:
    windows = cast(Matrix, dpss(muse.SAMPLES, NW=4, Kmax=7))
    windows.setflags(write=False)
    return windows


def _summary(values: Matrix, skip: int = 0) -> Matrix:
    """Trim each bin independently, then compress the smooth frequency profile."""
    k = int(len(values) * 0.15)
    mean = np.sort(values, axis=0)[k : len(values) - k].mean(axis=0)
    n = len(mean)
    basis = np.cos(np.pi / n * np.outer(np.arange(14), np.arange(n) + 0.5)) * np.sqrt(2 / n)
    basis[0] /= np.sqrt(2)
    return (basis[skip : skip + 12] @ mean).ravel()


def _coherence(cross: Spectrum) -> Matrix:
    diagonal = np.diagonal(cross, axis1=-2, axis2=-1).real
    scale = np.sqrt(np.maximum(diagonal, 1e-10))
    i, j = _PAIRS
    return cross.real[..., i, j] / (scale[..., i] * scale[..., j])


def features(volts: Matrix) -> Views:
    """Only native EEG in volts enters the encoder. Each taper stays within one epoch."""
    if len(volts) < MIN_CLEAN or not muse.quality(volts).all():
        raise ValueError("Insufficient clean Muse EEG")
    x = volts * 1e6
    x = x - x.mean(axis=-1, keepdims=True) - (x @ _TIME)[..., None] * _TIME / (_TIME @ _TIME)
    # Four quarter-Hz bins and seven DPSS spectra per one-Hz covariance, [2, 40) Hz.
    fft = np.fft.rfft(x[..., None, :] * _tapers(), axis=-1)[..., 8:160]
    y = fft.reshape(len(x), 4, 7, 38, 4).transpose(0, 3, 1, 2, 4).reshape(len(x), 38, 4, 28)
    cross = y @ y.conj().swapaxes(-1, -2) / 28
    eigenvalues, basis = np.linalg.eigh(cross)
    log_matrix = (
        basis * np.log(np.maximum(eigenvalues, 1e-7))[..., None, :]
    ) @ basis.conj().swapaxes(-1, -2)
    u, v = _UPPER
    i, j = _PAIRS
    spatial = log_matrix.real[..., u, v]
    power = np.diagonal(cross, axis1=-2, axis2=-1).real
    bipolar = power[..., i] + power[..., j] - 2 * cross.real[..., i, j]
    return (
        _summary(spatial),
        _summary(spatial[:, 13:37]),
        _summary(_coherence(np.linalg.inv(cross + np.eye(4) * 1e-7))),
        _summary(_coherence(cross)),
        _summary(log_matrix.imag[..., i, j]),
        _summary(np.diagonal(log_matrix, axis1=-2, axis2=-1).real, skip=2),
        _summary(np.log(np.maximum(bipolar, 1e-7))),
    )


def _vector(parts: Views, center: Views, scale: Views) -> Matrix:
    weighted: list[Matrix] = []
    for raw, mean, sd, weight in zip(parts, center, scale, _SHARES, strict=True):
        z = np.clip((raw - mean) / sd, -3, 3) * sd**0.1
        weighted.append(normalize(z) * np.sqrt(weight))
    return normalize(np.concatenate(weighted))


@dataclass(frozen=True, repr=False)
class MuseEncoder:
    """Cohort statistics in memory. No participant lookup or stored enrollment vectors."""

    center: Views
    scale: Views
    projection: Matrix
    early: Matrix
    late: Matrix
    paired: Matrix

    @classmethod
    def fit(cls, development: list[tuple[Matrix, Matrix]]) -> "MuseEncoder":
        """Each pair comes from one person on two different development days."""
        if len(development) < 3:
            raise ValueError("Insufficient development pairs")
        rows = [features(x) for pair in development for x in pair]
        stacks = tuple(np.stack(fields) for fields in zip(*rows, strict=True))
        center = tuple(field.mean(axis=0) for field in stacks)
        scale = tuple(np.maximum(field.std(axis=0), 1e-8) for field in stacks)
        vectors = np.stack([_vector(parts, center, scale) for parts in rows])
        a, b = vectors[::2], vectors[1::2]
        directions = normalize(a + b)
        # Ridge-regularized whitening in the span of paired spectral directions.
        w, v = np.linalg.eigh(directions @ directions.T)
        basis = directions.T @ v
        projection = (basis / (np.maximum(w, 0) + 0.1) ** 1.5) @ basis.T
        return cls(center, scale, projection, a.T @ a, b.T @ b, a.T @ b)

    def _project(self, volts: Matrix, *, check: bool) -> Matrix:
        x = _vector(features(volts), self.center, self.scale)
        if check:
            # Cosine between the probe's responses on the two training days.
            # Use population second moments, without an owner or a nearest-label decision.
            power = float(x @ self.early @ x) * float(x @ self.late @ x)
            if not power > 0 or not float(x @ self.paired @ x) >= AGREEMENT * np.sqrt(power):
                raise ValueError("Inconsistent Muse signal")
        return normalize(x @ self.projection + 0.1 * x)

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return np.stack([self._project(x, check=False) for x in reads])

    def probe(self, volts: Matrix) -> Matrix:
        return self._project(volts, check=True)


@cache
def public_model() -> MuseEncoder:
    """Fit once per engine from the checksum-pinned public development recordings."""
    return MuseEncoder.fit(muse.development())
