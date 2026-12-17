"""Offline spectral comparison across visits. No session identifiers enter inference."""

from dataclasses import dataclass
from itertools import pairwise
from typing import Literal

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .encoder import SAMPLE_RATE, WINDOW, Matrix, normalize

type Mode = Literal["open", "closed", "both"]
MODES: tuple[Mode, ...] = ("open", "closed", "both")
EDGES = (2, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 21, 25, 30, 35, 40)
BANDS = len(EDGES) - 1
_COMPONENTS = 8
_ROW, _COL = np.triu_indices(4)
SPATIAL = _COMPONENTS * len(_ROW)
DIMENSIONS = SPATIAL + BANDS
_FRAME = 2 * SAMPLE_RATE
_TAPER = np.hanning(_FRAME)
_TIME = np.linspace(-1, 1, _FRAME)
# First rows of an orthonormal DCT-II along the nonuniform frequency band axis.
_DCT = np.cos(
    np.pi / BANDS * np.outer(np.arange(_COMPONENTS), np.arange(BANDS) + 0.5)
) * np.sqrt(2 / BANDS)
_DCT[0] /= np.sqrt(2)


def _features(samples: Matrix) -> Matrix:
    """Keep every tapered frame inside one four-second window."""
    if (
        samples.ndim != 2
        or samples.shape[0] != 4
        or not samples.shape[1]
        or samples.shape[1] % WINDOW
        or not np.isfinite(samples).all()
        or np.any(np.abs(samples) > 1)
    ):
        raise ValueError("Expected complete four-second windows of four channels in volts")
    windows = samples.reshape(4, -1, WINDOW).swapaxes(0, 1)
    if np.any(np.ptp(windows, axis=-1) == 0):
        raise ValueError("Flat EEG channel")
    frames = sliding_window_view(windows * 1e6, _FRAME, axis=-1)[:, :, :: _FRAME // 4, :]
    frames = frames - frames.mean(axis=-1, keepdims=True)
    slope = (frames @ _TIME) / (_TIME @ _TIME)
    frames -= slope[..., None] * _TIME
    spectrum = np.fft.rfft(frames * _TAPER, axis=-1)
    covariance: list[Matrix] = []
    for low, high in pairwise(EDGES):
        bins = spectrum[..., 2 * low : 2 * high].reshape(len(windows), 4, -1)
        covariance.append((bins @ bins.conj().swapaxes(-1, -2)).real / bins.shape[-1])
    bands = np.stack(covariance, axis=1)
    values, axes = np.linalg.eigh(bands)
    if np.any(values[..., 0] <= 1e-8):
        raise ValueError("Degenerate channel covariance")
    logarithm = (axes * np.log(values)[..., None, :]) @ axes.swapaxes(-1, -2)
    spatial = (_DCT @ logarithm[..., _ROW, _COL]).reshape(len(windows), SPATIAL)
    temporal = (np.log(bands[..., 2, 2]) + np.log(bands[..., 3, 3])) / 2
    return np.concatenate((spatial, temporal), axis=-1)


def features(samples: Matrix, mode: Mode) -> Matrix:
    """Combined input contains equal-length recordings ordered eyes open, then closed."""
    if mode == "both":
        if samples.ndim != 3 or samples.shape[0] != 2:
            raise ValueError("Expected paired eyes-open and eyes-closed recordings")
        return 0.4 * _features(samples[0]) + 0.6 * _features(samples[1])
    if mode not in MODES:
        raise ValueError("Unknown recording condition")
    return _features(samples)


@dataclass(frozen=True, repr=False)
class Projection:
    """Robust scaling followed by a shared, regularized whitening transform."""

    median: Matrix
    scale: Matrix
    center: Matrix
    whitening: Matrix

    def project(self, x: Matrix) -> Matrix:
        scaled = np.clip((x - self.median) / self.scale, -3, 3)
        return normalize((scaled - self.center) @ self.whitening)


@dataclass(frozen=True)
class LongitudinalEncoder:
    """Research-only model with fixed duration-specific verification cutoffs."""

    mode: Mode
    spatial: Projection
    temporal: Projection
    thresholds: dict[int, float]

    def embed(self, samples: Matrix) -> Matrix:
        """Give the two branches equal cosine weight after averaging their unit vectors."""
        x = features(samples, self.mode)
        a = normalize(self.spatial.project(x[:, :SPATIAL]).mean(axis=0))
        b = normalize(self.temporal.project(x[:, SPATIAL:]).mean(axis=0))
        return np.concatenate((a, b)) / np.sqrt(2)

    def threshold(self, seconds: int) -> float:
        if seconds not in self.thresholds:
            raise ValueError("Unsupported verification duration")
        return self.thresholds[seconds]
