"""Local EEGMMIDB research embeddings. No device identity or recording metadata."""

from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict

type Matrix = NDArray[np.float64]

SAMPLE_RATE = 160
WINDOW = 4 * SAMPLE_RATE
DURATIONS = (4, 12, 20, 60)
DIMENSIONS = 16
MODEL = Path(__file__).resolve().parents[3] / "ml" / "models" / "metric-v1.json"
_EDGES = (1, 4, 8, 13, 20, 30, 40)
_FRAME = 2 * SAMPLE_RATE
_TAPER = np.hanning(_FRAME)
_FREQUENCIES = np.fft.rfftfreq(_FRAME, d=1 / SAMPLE_RATE)
_ROW, _COL = np.triu_indices(4)
FEATURES = len(_ROW) * (len(_EDGES) - 1)


def spectral_features(samples: Matrix) -> Matrix:
    """Extract log spectral covariances from complete 4 s windows, in AF7/AF8/T9/T10 order."""
    return log_covariances(samples, _EDGES)


def log_covariances(
    samples: Matrix, edges: tuple[int, ...], *, detrend: bool = False
) -> Matrix:
    """Keep FFT frames inside the current window for both research protocols."""
    if samples.ndim != 2 or samples.shape[0] != 4 or samples.shape[1] < WINDOW:
        raise ValueError("Expected four EEG channels and at least four seconds")
    if not np.isfinite(samples).all() or np.any(np.abs(samples) > 1):
        raise ValueError("Expected finite EEG measurements in volts")
    count = samples.shape[1] // WINDOW
    windows = samples[:, : count * WINDOW].reshape(4, count, WINDOW).swapaxes(0, 1)
    if np.any(np.ptp(windows, axis=-1) == 0):
        raise ValueError("Flat EEG channel")

    # Three overlapping Hann frames per independent verification window.
    frames = np.stack([windows[:, :, i : i + _FRAME] for i in (0, SAMPLE_RATE, _FRAME)], axis=2)
    frames = (frames - frames.mean(axis=-1, keepdims=True)) * 1e6
    if detrend:
        time = np.linspace(-1, 1, _FRAME)
        slope = (frames @ time) / (time @ time)
        frames -= slope[..., None] * time
    spectrum = np.fft.rfft(frames * _TAPER, axis=-1)
    bands: list[Matrix] = []
    for lo, hi in pairwise(edges):
        bins = spectrum[..., (_FREQUENCIES >= lo) & (_FREQUENCIES < hi)].reshape(count, 4, -1)
        covariance = (bins @ bins.conj().swapaxes(-1, -2)).real
        values, axes = np.linalg.eigh(covariance)
        if np.any(values[:, 0] <= 1e-8):
            raise ValueError("Degenerate channel covariance")
        log_covariance = (axes * np.log(values)[:, None, :]) @ axes.swapaxes(-1, -2)
        bands.append(log_covariance[:, _ROW, _COL])
    return np.concatenate(bands, axis=1)


def normalize(vectors: Matrix) -> Matrix:
    """Require nonzero finite directions before computing cosine similarity."""
    norms = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms <= 0):
        raise ValueError("Invalid EEG embedding")
    return vectors / norms


class _Bundle(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    version: Literal["noha-metric-v1"]
    center: list[float]
    projection: list[list[float]]
    thresholds: dict[str, float]


@dataclass(frozen=True)
class Encoder:
    """A shared projection and calibration thresholds. Contains no enrollment vectors."""

    center: Matrix = field(repr=False)
    projection: Matrix = field(repr=False)
    thresholds: dict[int, float]

    @classmethod
    def load(cls, path: Path = MODEL) -> "Encoder":
        """Read plain JSON coefficients without executing serialized model code."""
        bundle = _Bundle.model_validate_json(path.read_bytes())
        center = np.asarray(bundle.center, dtype=np.float64)
        projection = np.asarray(bundle.projection, dtype=np.float64)
        if (
            center.shape != (FEATURES,)
            or projection.shape != (FEATURES, DIMENSIONS)
            or np.linalg.matrix_rank(projection) != DIMENSIONS
            or set(bundle.thresholds) != {str(seconds) for seconds in DURATIONS}
            or any(not 0 < value <= 1 for value in bundle.thresholds.values())
        ):
            raise ValueError("Incompatible model dimensions or calibration")
        return cls(center, projection, {int(k): v for k, v in bundle.thresholds.items()})

    def encode(self, samples: Matrix) -> Matrix:
        """Return one unit vector per complete four-second window of 160 Hz EEG in volts."""
        return normalize((spectral_features(samples) - self.center) @ self.projection)

    def embed(self, samples: Matrix) -> Matrix:
        """Pool complete windows into one direction with equal weight per window."""
        return normalize(self.encode(samples).mean(axis=0))

    def threshold(self, seconds: int) -> float:
        """Use only durations calibrated against a 60 s enrollment template."""
        if seconds not in self.thresholds:
            raise ValueError("Unsupported verification duration")
        return self.thresholds[seconds]
