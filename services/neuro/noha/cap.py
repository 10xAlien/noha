"""Offline laboratory cap research. Independent of the wearable authentication pipeline."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from .encoder import SAMPLE_RATE, Matrix, normalize

type Mode = Literal["open", "closed", "paired"]
type Mask = NDArray[np.bool_]
CHANNELS = 61
BANDS = 16
FEATURES = CHANNELS * BANDS
DURATIONS = (20, 60)
BLOCK = 20 * SAMPLE_RATE
_FRAME = 2 * SAMPLE_RATE
_TAPER = np.hanning(_FRAME)


def features(samples: Matrix) -> Matrix:
    """Extract one 61 × 16 log-spectrum per disjoint 20 s block in the fixed cap order."""
    return _features(samples, None)


def _features(samples: Matrix, valid: Mask | None) -> Matrix:
    if samples.shape not in ((CHANNELS, BLOCK), (CHANNELS, 3 * BLOCK)):
        raise ValueError("Expected 20 or 60 seconds of 61-channel cap EEG")
    blocks: list[Matrix] = []
    for i, x in enumerate(np.split(samples, samples.shape[1] // BLOCK, axis=1)):
        keep = None
        if valid is not None:
            epochs = valid[i * 5 : (i + 1) * 5]
            if epochs.sum() < 2:
                continue
            if not epochs.all():
                keep = np.repeat(epochs, 4 * SAMPLE_RATE)
                # Preserve original time indices. Never splice across a rejected epoch.
                x = np.where(keep, x, 0)
        retained = x if keep is None else x[:, keep]
        if not np.isfinite(retained).all() or np.any(np.abs(retained) > 1):
            raise ValueError("Expected finite EEG in volts")
        if np.any(np.ptp(retained, axis=-1) == 0):
            raise ValueError("Flat EEG channel")
        microvolts = x * 1e6
        referenced = microvolts - microvolts.mean(axis=0)
        clean = referenced if keep is None else referenced[:, keep]
        if np.all(x == x[0]) or np.any(np.ptp(clean, axis=-1) == 0):
            raise ValueError("Degenerate common-average reference")
        frames = np.lib.stride_tricks.sliding_window_view(referenced, _FRAME, axis=1)
        frames = frames[:, ::SAMPLE_RATE]
        if keep is not None:
            masks = np.lib.stride_tricks.sliding_window_view(keep, _FRAME)[::SAMPLE_RATE]
            frames = frames[:, masks.all(axis=-1)]
        frames = frames - frames.mean(axis=-1, keepdims=True)
        # Half-Hz bins [4, 36). Log before pooling limits the effect of transient energy.
        spectrum = np.fft.rfft(frames * _TAPER, axis=-1)[..., 8:72]
        power = np.log(np.maximum(np.abs(spectrum) ** 2, 1e-10)).mean(axis=1)
        blocks.append(power.reshape(CHANNELS, BANDS, 4).mean(axis=-1).ravel())
    return np.stack(blocks)


@dataclass(frozen=True, repr=False)
class CapMetric:
    """Development statistics and a low-rank correction for within-person variation."""

    center: Matrix
    scale: Matrix
    correction: Matrix

    def project(self, x: Matrix) -> Matrix:
        if x.shape[-1] != FEATURES or not np.isfinite(x).all():
            raise ValueError("Invalid cap features")
        z = np.clip((x - self.center) / self.scale, -3, 3)
        return normalize(z - (z @ self.correction.T) @ self.correction)


@dataclass(frozen=True, repr=False)
class CapEncoder:
    """The paired mode expects open rows above closed rows. Time is per condition."""

    mode: Mode
    metrics: tuple[CapMetric, ...]
    thresholds: dict[int, float]

    def encode(self, samples: Matrix) -> Matrix:
        return self._encode(samples, None)

    def _encode(self, samples: Matrix, valid: Mask | None) -> Matrix:
        count = 2 if self.mode == "paired" else 1
        if len(self.metrics) != count or samples.ndim != 2 or len(samples) != CHANNELS * count:
            raise ValueError("Unexpected cap condition count")
        streams = np.split(samples, count, axis=0)
        blocks = [
            metric.project(_features(x, valid))
            for metric, x in zip(self.metrics, streams, strict=True)
        ]
        return normalize(np.concatenate(blocks, axis=-1))

    def embed(self, samples: Matrix) -> Matrix:
        return normalize(self.encode(samples).mean(axis=0))

    def embed_clean(self, samples: Matrix, valid: Mask) -> Matrix:
        """Pool retained paired blocks using one shared four-second quality mask."""
        if self.mode != "paired" or samples.shape != (2 * CHANNELS, 3 * BLOCK):
            raise ValueError("Expected paired full-minute cap data")
        mask = np.asarray(valid)
        if mask.shape != (15,) or mask.dtype != np.bool_ or mask.sum() < 10:
            raise ValueError("Expected a boolean mask with at least 10 clean epochs of 15")
        return normalize(self._encode(samples, mask).mean(axis=0))

    def threshold(self, seconds: int) -> float:
        if seconds not in DURATIONS:
            raise ValueError("Expected 20 or 60 seconds per condition")
        return self.thresholds[seconds]
