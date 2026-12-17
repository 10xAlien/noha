"""Conservative EEG wake screening for local proof requests."""

from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict

from .encoder import SAMPLE_RATE, Matrix
from .matching import usable

type Alertness = Literal["unknown", "awake", "drowsy", "asleep"]
LABELS: tuple[Alertness, ...] = ("awake", "drowsy", "asleep", "unknown")
MODEL = Path(__file__).resolve().parents[3] / "ml" / "models" / "alertness-v1.json"
WEARABLE = MODEL.with_name("alertness-headband-v1.json")
EPOCH = 30
HIDDEN = 16
MAX_GAIN_RATIO = 8
_BANDS = (0.5, 2, 4, 6, 8, 10, 12, 14, 16, 20, 26, 32, 38)
FEATURES = (len(_BANDS) - 1 + 2) * 3 * 2


def distinct_channels(samples: Matrix) -> bool:
    """Reject duplicated or inverted inputs despite channel offsets or gain changes."""
    centered = samples - samples.mean(axis=1, keepdims=True)
    length = np.linalg.norm(centered, axis=1, keepdims=True)
    if np.any(length == 0):
        return False
    normalized = centered / length
    return bool(np.max(np.abs(np.triu(normalized @ normalized.T, 1))) < 0.99999)


def stable_gain(samples: Matrix) -> bool:
    """Catch large changes hidden by normalizing each 30-second epoch separately."""
    seconds = samples.reshape(len(samples), 2, EPOCH, SAMPLE_RATE)
    # Use the median of the one-second deviations so brief blinks do not set the scale.
    levels = np.median(seconds.std(axis=-1), axis=-1)
    return bool((levels.max(axis=1) <= MAX_GAIN_RATIO * levels.min(axis=1)).all())


def features(epochs: Matrix, rate: int) -> Matrix:
    """Summarize gain-normalized spectra by epoch and by front/back electrode group."""
    if (
        rate not in (100, SAMPLE_RATE)
        or epochs.ndim != 3
        or epochs.shape[1] not in (2, 4)
        or epochs.shape[2] != EPOCH * rate
        or not np.isfinite(epochs).all()
    ):
        raise ValueError("Expected complete 30-second EEG epochs")
    # A two-second frame always has 0.5 Hz bins, including at the original EDF rate.
    frames = epochs.reshape(*epochs.shape[:2], -1, 2 * rate)
    centered = frames - frames.mean(axis=-1, keepdims=True)
    power = np.abs(np.fft.rfft(centered * np.hanning(2 * rate), axis=-1)) ** 2
    bands = np.stack(
        [power[..., int(2 * lo) : int(2 * hi)].sum(axis=-1) for lo, hi in pairwise(_BANDS)],
        axis=-1,
    )
    total = bands.sum(axis=-1, keepdims=True).clip(min=1e-24)
    log_power = np.log((bands / total).clip(min=1e-12))
    relative = power[..., 1:76] / total
    entropy = -(relative * np.log(relative.clip(min=1e-12))).sum(axis=-1, keepdims=True)
    amplitude = np.log(total / np.median(total, axis=2, keepdims=True))
    detail = np.concatenate((log_power, entropy, amplitude), axis=-1)
    summary = np.concatenate(
        (detail.mean(axis=2), detail.std(axis=2), np.abs(np.diff(detail, axis=2)).mean(axis=2)),
        axis=-1,
    )
    return (
        summary.reshape(len(epochs), 2, -1, summary.shape[-1])
        .mean(axis=2)
        .reshape(-1, FEATURES)
    )


class _Bundle(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    version: Literal["noha-alertness-v1", "noha-alertness-headband-v1"]
    mean: list[float]
    scale: list[float]
    hidden: list[list[float]]
    coefficients: list[list[float]]
    margin: float


@dataclass(frozen=True)
class WakeModel:
    mean: Matrix
    scale: Matrix
    hidden: Matrix
    coefficients: Matrix
    margin: float
    wearable: bool = False

    @classmethod
    def load(cls, path: Path = WEARABLE) -> "WakeModel":
        params = _Bundle.model_validate_json(path.read_bytes())
        model = cls(
            np.array(params.mean),
            np.array(params.scale),
            np.array(params.hidden),
            np.array(params.coefficients),
            params.margin,
            params.version == "noha-alertness-headband-v1",
        )
        width = 3 * HIDDEN if model.wearable else HIDDEN
        if (
            model.mean.shape != (FEATURES,)
            or model.scale.shape != (FEATURES,)
            or np.any(model.scale <= 0)
            or model.hidden.shape != (FEATURES + 1, width)
            or model.coefficients.shape != (width, 3)
            or model.margin < 4
        ):
            raise ValueError("Invalid wake model")
        return model

    def predict(self, vectors: Matrix) -> list[Alertness]:
        standardized = (vectors - self.mean) / self.scale
        inputs = np.clip(standardized, -4, 4) if self.wearable else standardized
        logits = np.tanh(inputs @ self.hidden[:-1] + self.hidden[-1]) @ self.coefficients
        # Reserve an explicit unknown class for outliers, low confidence and ambiguous wake.
        result: list[Alertness] = []
        for z, row in zip(standardized, logits, strict=True):
            best = int(np.argmax(row))
            gap = float(row[best] - np.logaddexp.reduce(np.delete(row, best)))
            if (
                not np.isfinite(z).all()
                or np.max(np.abs(z)) > 6
                or gap < (self.margin if best == 0 else 0.4)
            ):
                result.append("unknown")
            else:
                result.append(LABELS[best])
        return result

    def classify(self, samples: Matrix) -> Alertness:
        if (
            samples.shape != (4, EPOCH * SAMPLE_RATE)
            or not usable(samples)
            or not distinct_channels(samples)
        ):
            return "unknown"
        if self.wearable:
            samples = samples[:2]
        return self.predict(features(samples[None], SAMPLE_RATE))[0]

    def gate(self, samples: Matrix) -> Alertness:
        """Require two nonoverlapping 30-second windows. A lone wake label stays unknown."""
        size = EPOCH * SAMPLE_RATE
        if samples.ndim != 2 or samples.shape[0] != 4 or samples.shape[1] < size:
            return "unknown"
        recent = self.classify(samples[:, -size:])
        if recent != "awake":
            return recent
        if samples.shape[1] < size * 2:
            return "unknown"
        pair = samples[:, -2 * size :]
        # Also check contact at the junction of the two epochs.
        edge = pair[:, size - SAMPLE_RATE // 2 : size + SAMPLE_RATE // 2]
        if (
            self.classify(pair[:, :size]) != "awake"
            or not usable(edge)
            or not stable_gain(pair)
        ):
            return "unknown"
        return "awake"
