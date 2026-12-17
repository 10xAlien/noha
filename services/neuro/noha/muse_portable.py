"""Pairwise Muse spectral comparison against two readings from one enrollment date.

Each reading is an independent 428-vector. No other wearer's enrollment, label or
recording date enters the comparison. A match is EEG evidence for a separate gate.
"""

from itertools import pairwise

import numpy as np
from numpy.typing import NDArray

from data import muse as signals
from data import muse_single

from .encoder import Matrix, normalize
from .muse import _PAIRS, _TIME, _UPPER, _tapers  # pyright: ignore[reportPrivateUsage]

MIN_CLEAN = muse_single.MIN_CLEAN
WIDTH = 428
CUT1 = 1.39
CUT2 = -0.064
LIMIT = 0.052
_BANDS = (2, 6, 8, 10, 12, 15, 20, 27, 35, 40)
_EPOCH_WIDTH = 38 * 10 + 14 * 6 + 9 * 16
_SPATIAL, _POWER = slice(0, 100), slice(100, 140)
_DETAIL, _PHASE, _COHERENCE = slice(140, 212), slice(212, 284), slice(284, WIDTH)


def _basis(n: int) -> Matrix:
    """First fourteen orthonormal DCT-II coefficients across frequency bins."""
    x = np.cos(np.pi / n * np.outer(np.arange(14), np.arange(n) + 0.5)) * np.sqrt(2 / n)
    x[0] /= np.sqrt(2)
    return x


_FULL, _LOW = _basis(38), _basis(14)


def epochs(volts: Matrix) -> Matrix:
    """Compute each clean [4, 1024] epoch separately, in native Muse channel order."""
    if volts.ndim != 3 or len(volts) < MIN_CLEAN or not signals.quality(volts).all():
        raise ValueError("Insufficient clean Muse EEG")
    x = volts * 1e6
    x = x - x.mean(axis=-1, keepdims=True) - (x @ _TIME)[..., None] * _TIME / (_TIME @ _TIME)
    # Seven tapers and four quarter-Hz bins per cross-spectrum, 2 <= f < 40 Hz.
    fft = np.fft.rfft(x[..., None, :] * _tapers(), axis=-1)[..., 8:160]
    y = fft.reshape(len(x), 4, 7, 38, 4).transpose(0, 3, 1, 2, 4).reshape(len(x), 38, 4, 28)
    cross = y @ y.conj().swapaxes(-1, -2) / 28
    values, axes = np.linalg.eigh(cross)
    log = (axes * np.log(values.clip(1e-7))[..., None, :]) @ axes.conj().swapaxes(-1, -2)

    # Normalize after pooling each band so the low-power bins have less influence.
    bands = np.stack([cross[:, lo - 2 : hi - 2].mean(1) for lo, hi in pairwise(_BANDS)], axis=1)
    scale = np.sqrt(np.diagonal(bands, axis1=-2, axis2=-1).real.clip(1e-8))
    coh = bands / scale[..., None] / scale[..., None, :]
    u, v = _UPPER
    i, j = _PAIRS
    paired = np.concatenate([coh.real[..., u, v], coh.imag[..., i, j]], axis=-1)
    fields = (log.real[..., u, v], log.imag[:, :14, i, j], paired)
    return np.concatenate([field.reshape(len(x), -1) for field in fields], axis=1)


def summarize(features: Matrix) -> Matrix:
    """Trim 15% from each tail of each bin for this reading or contiguous slice."""
    if (
        features.ndim != 2
        or features.shape[1] != _EPOCH_WIDTH
        or len(features) < MIN_CLEAN
        or not np.isfinite(features).all()
    ):
        raise ValueError("Invalid Muse epoch features")
    k = int(len(features) * 0.15)
    mean = np.sort(features, axis=0)[k : len(features) - k].mean(axis=0)
    spatial = _FULL @ mean[:380].reshape(38, 10)
    phase = mean[380:464].reshape(14, 6)
    return np.concatenate(
        (
            spatial[2:12].ravel(),
            spatial[4:14, [0, 4, 7, 9]].ravel(),
            (_LOW[2:] @ phase).ravel(),
            phase[:12].ravel(),
            mean[464:],
        )
    )


def transform(volts: Matrix) -> Matrix:
    return summarize(epochs(volts))


def _cosine(x: Matrix, y: Matrix) -> Matrix:
    return np.sum(normalize(x) * normalize(y), axis=-1)


def _rms(x: Matrix) -> Matrix:
    return np.sqrt(np.mean(x * x, axis=-1))


def scores(a: Matrix, b: Matrix, probe: Matrix) -> tuple[Matrix, Matrix]:
    """Return spectral and coherence evidence. Leading dimensions broadcast."""
    for x in (a, b, probe):
        if x.shape[-1:] != (WIDTH,) or not np.isfinite(x).all():
            raise ValueError("Invalid Muse descriptor")
    center = (a + b) * 0.5
    spatial = _cosine(probe[..., _SPATIAL], center[..., _SPATIAL])
    power = _cosine(probe[..., _POWER], center[..., _POWER])
    # Require fine phase agreement with both readings. Measure broad phase
    # against their mean and coherence against the more distant reading.
    detail = np.minimum(
        _cosine(probe[..., _DETAIL], a[..., _DETAIL]),
        _cosine(probe[..., _DETAIL], b[..., _DETAIL]),
    )
    phase = _rms(probe[..., _PHASE] - center[..., _PHASE])
    coherence = np.maximum(
        _rms(probe[..., _COHERENCE] - a[..., _COHERENCE]),
        _rms(probe[..., _COHERENCE] - b[..., _COHERENCE]),
    )
    spectral = spatial + 0.5 * power + 0.1 * detail - 0.5 * phase
    return spectral, -coherence + 0.02 * detail - 0.2 * phase


def slope(a: Matrix, b: Matrix, probe: Matrix) -> Matrix:
    """Compare adjacent-band changes in real coherence with the enrollment mean."""
    diff = probe[..., _COHERENCE] - 0.5 * (a[..., _COHERENCE] + b[..., _COHERENCE])
    real = diff.reshape(*diff.shape[:-1], 9, 16)[..., :10]
    return _rms(np.diff(real, axis=-2).reshape(*diff.shape[:-1], 80))


def matches(a: Matrix, b: Matrix, probe: Matrix) -> NDArray[np.bool_]:
    """Compare the two independent recordings, including fine spectral structure."""
    spectral, coherence = scores(a, b, probe)
    delta = slope(a, b, probe)
    center = 0.5 * (a + b)
    # A shifted coherence profile requires corroboration by power, fine
    # phase and absolute spatial distance, not cosine similarity alone.
    detail = (
        (delta <= 0.070)
        & (_cosine(probe[..., _POWER], center[..., _POWER]) >= 0.90)
        & (_cosine(probe[..., _DETAIL], center[..., _DETAIL]) >= 0.05)
        & (_rms(probe[..., _SPATIAL] - center[..., _SPATIAL]) <= 0.165)
    )
    return ((spectral >= CUT1) & ((delta <= LIMIT) | detail)) | (coherence >= CUT2)


def embedding(descriptor: Matrix) -> Matrix:
    """The vault always receives a vector computed from the current reading alone."""
    if descriptor.shape[-1:] != (WIDTH,):
        raise ValueError("Invalid Muse descriptor")
    return normalize(
        np.concatenate(
            [
                normalize(descriptor[..., _SPATIAL]),
                0.6 * normalize(descriptor[..., _POWER]),
                0.3 * normalize(descriptor[..., _DETAIL]),
            ],
            axis=-1,
        )
    )
