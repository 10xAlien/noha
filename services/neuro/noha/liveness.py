"""Check a completed local blink cue. Never infer identity from ocular events."""

from itertools import combinations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from numpy.typing import NDArray

from .presence import Challenge
from .protocol import Result

type Samples = NDArray[np.float64]
SAMPLE_RATE = 160
SLOT = 3 * SAMPLE_RATE // 2
LENGTH = 3 * SLOT
_WINDOW = np.hanning(13)
_KERNEL = _WINDOW / _WINDOW.sum()


def _count(slot: Samples) -> int:
    # Analyze only a completed slot. No filter state crosses cue boundaries.
    smooth = np.stack(
        [np.convolve(np.pad(row, 6, mode="edge"), _KERNEL, mode="valid") for row in slot]
    )
    local = sliding_window_view(np.pad(smooth, ((0, 0), (60, 60)), mode="edge"), 121, axis=1)
    detrended = smooth - np.median(local, axis=-1)
    frontal = detrended[:2].mean(axis=0)
    threshold = max(55.0, 4 * 1.4826 * float(np.median(np.abs(frontal))))
    # Group adjacent above-threshold samples into one excursion.
    crossings = np.diff(np.r_[False, frontal >= threshold, False].astype(np.int8))
    onsets = np.flatnonzero(crossings == 1)
    offsets = np.flatnonzero(crossings == -1)
    peaks: list[int] = []
    for start, stop in zip(onsets, offsets, strict=True):
        peak = int(start + np.argmax(frontal[start:stop]))
        if peak < 24 or peak >= SLOT - 24 or (peaks and peak - peaks[-1] < 40):
            return -1

        # Require a pulse with measurable rise and fall, not a single impulse or drift.
        half = frontal[peak] / 2
        before = np.flatnonzero(frontal[:peak] < half)
        after = np.flatnonzero(frontal[peak:] < half)
        if not before.size or not after.size:
            return -1
        width = peak + int(after[0]) - int(before[-1]) - 1
        if not 8 <= width <= 50:
            return -1

        # Both frontal channels must rise together above the temporal activity.
        if min(detrended[:2, peak]) < 0.6 * frontal[peak]:
            return -1
        maxima = np.argmax(detrended[:2, peak - 12 : peak + 13], axis=1)
        if abs(int(maxima[0]) - int(maxima[1])) > 8:
            return -1
        if np.max(np.abs(detrended[2:, peak])) > 0.65 * frontal[peak]:
            return -1
        peaks.append(peak)
    return len(peaks)


def _pattern(samples: Samples) -> tuple[int, ...] | None:
    if samples.shape != (4, LENGTH) or samples.dtype.kind != "f":
        return None
    if not np.isfinite(samples).all() or np.max(np.abs(samples)) >= 0.001:
        return None
    uv = samples.astype(np.float64) * 1e6
    steps = np.abs(np.diff(uv, axis=1))
    if np.max(steps) > 300 or sliding_window_view(steps == 0, 7, axis=1).all(axis=-1).any():
        return None
    if any(np.array_equal(a, b) for a, b in combinations(uv, 2)):
        return None
    if np.any(uv.reshape(4, 3, SLOT).std(axis=2) < 1):
        return None
    return tuple(_count(uv[:, i : i + SLOT]) for i in range(0, LENGTH, SLOT))


def detect(challenge: Challenge, samples: Samples, *, simulated: bool = False) -> Result:
    """Match three 1.5 s slots in volts, AF7/AF8/T9/T10 at 160 Hz.

    The trusted caller must label all fixtures simulated, track continuity and
    pass the result to PresenceMachine.resolve for intent and deadline checks.
    """
    valid = len(challenge.pattern) == 3 and all(n in (1, 2) for n in challenge.pattern)
    passed = valid and _pattern(samples) == challenge.pattern
    return Result(id=challenge.id, passed=passed, simulated=simulated)
