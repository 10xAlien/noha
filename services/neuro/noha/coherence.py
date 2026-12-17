"""Four-channel multitaper EEG features. Inputs are paired eyes-open and closed rest."""

from dataclasses import dataclass
from functools import cache
from typing import cast

import numpy as np
from scipy.signal.windows import dpss  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

from .encoder import WINDOW, Matrix, normalize
from .joint import DIMENSIONS as BASE_WIDTH
from .joint import JointEncoder
from .longitudinal import Projection

_BINS = 38
_COMPONENTS = 12
_PAIRS = np.triu_indices(4, k=1)
_TRIANGLE = np.triu_indices(4)
_TIME = np.linspace(-1, 1, WINDOW)
_DCT = np.cos(
    np.pi / _BINS * np.outer(np.arange(_COMPONENTS + 2), np.arange(_BINS) + 0.5)
) * np.sqrt(2 / _BINS)
_DCT[0] /= np.sqrt(2)
WIDTHS = (_COMPONENTS * 10, _COMPONENTS * 6, _COMPONENTS * 6)
DIMENSIONS = BASE_WIDTH + 2 * sum(WIDTHS)
type Features = tuple[Matrix, Matrix, Matrix]
type Branch = tuple[Projection, Projection]


@cache
def _tapers() -> Matrix:
    windows = cast(Matrix, dpss(WINDOW, NW=7, Kmax=13))
    windows.setflags(write=False)
    return windows


def features(pair: Matrix) -> Features:
    """Calculate all statistics within a single four-second epoch, before any pooling."""
    if (
        pair.ndim != 3
        or pair.shape[:2] != (2, 4)
        or not pair.shape[-1]
        or pair.shape[-1] % WINDOW
        or not np.isfinite(pair).all()
        or np.max(np.abs(pair)) > 1
    ):
        raise ValueError("Expected complete paired four-channel epochs in volts")
    x = pair.reshape(2, 4, -1, WINDOW).swapaxes(1, 2)
    x = x - x.mean(axis=-1, keepdims=True) - (x @ _TIME)[..., None] * _TIME / (_TIME @ _TIME)
    spectra = np.fft.rfft(x[..., None, :] * _tapers(), axis=-1)[..., 8:160]
    # 2 to <40 Hz, with four bins and thirteen tapers per 1 Hz band.
    bins = spectra.reshape(*spectra.shape[:-1], _BINS, 4).transpose(0, 1, 4, 2, 3, 5)
    frames = bins.reshape(2, x.shape[1], _BINS, 4, -1)
    cross = frames @ frames.conj().swapaxes(-1, -2)
    values, axes = np.linalg.eigh(cross)
    if not np.isfinite(values).all() or np.any(values[..., 0] <= 1e-12 * values[..., -1]):
        raise ValueError("Degenerate cross-spectrum")
    log_spectrum = (axes * np.log(values)[..., None, :]) @ axes.conj().swapaxes(-1, -2)
    a, b = _PAIRS
    u, v = _TRIANGLE
    power = np.diagonal(cross, axis1=-1, axis2=-2).real
    real = cross[..., a, b].real / np.sqrt(power[..., a] * power[..., b])
    if np.any(np.abs(real) >= 1):
        raise ValueError("Degenerate coherency")

    def components(data: Matrix, skip: int = 0) -> Matrix:
        coefficients = _DCT[skip : skip + _COMPONENTS] @ data
        return coefficients.reshape(2, x.shape[1], -1)

    return (
        components(log_spectrum.real[..., u, v], skip=2),
        components(np.arctanh(real)),
        components(log_spectrum.imag[..., a, b]),
    )


@dataclass(frozen=True, repr=False)
class CoherenceEncoder:
    base: JointEncoder
    shape: Branch
    coherence: Branch
    lag: Branch

    def pool(self, reference: Matrix, values: Features) -> Matrix:
        parts = [np.sqrt(0.30) * reference]
        for (paired, closed), data, share in zip(
            (self.shape, self.coherence, self.lag), values, (0.30, 0.20, 0.20), strict=True
        ):
            opened_x, closed_x = data
            combined = paired.project(0.4 * opened_x + 0.6 * closed_x)
            for view in (combined, closed.project(closed_x)):
                parts.append(np.sqrt(share / 2) * normalize(view.mean(axis=-2)))
        return np.concatenate(parts, axis=-1)

    def embed(self, paired: Matrix) -> Matrix:
        return self.pool(self.base.embed(paired), features(paired))
