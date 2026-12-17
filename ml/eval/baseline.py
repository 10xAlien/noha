"""Offline, cross-condition EEGMMIDB pilot. Never used for account decisions."""

import json
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from scipy import signal

from data.eegmmidb import CHANNELS, SAMPLE_RATE, load_replay, prepare

type Matrix = NDArray[np.float64]

CALIBRATION = range(3, 9)
HELD_OUT = range(9, 15)
WINDOW_SECONDS = 4
WINDOW = WINDOW_SECONDS * SAMPLE_RATE
WINDOW_COUNT = 15
BAND_EDGES = (1, 4, 8, 13, 30, 40)
FAR_TARGET = 0.01
OUTPUT = Path(__file__).parents[1] / "metrics" / "baseline.json"


def features(recording: Matrix) -> Matrix:
    """Keep windows disjoint and avoid filtering across verification attempts."""
    n = WINDOW_COUNT * WINDOW
    if (
        recording.ndim != 2
        or recording.shape[0] != len(CHANNELS)
        or recording.shape[1] < n
        or not np.isfinite(recording).all()
    ):
        raise ValueError("Expected a complete four-channel baseline")
    windows = recording[:, :n].reshape(len(CHANNELS), WINDOW_COUNT, WINDOW).swapaxes(0, 1)
    sos = signal.butter(4, (1, 40), fs=SAMPLE_RATE, btype="bandpass", output="sos")
    x = signal.sosfiltfilt(sos, windows * 1e6, axis=-1)
    x -= x.mean(axis=1, keepdims=True)
    frequencies, density = signal.welch(
        x, fs=SAMPLE_RATE, window="hann", nperseg=2 * SAMPLE_RATE
    )
    powers = [
        density[:, :, (frequencies >= lo) & (frequencies < hi)].sum(axis=-1) * frequencies[1]
        for lo, hi in pairwise(BAND_EDGES)
    ]
    log_power = np.log(np.maximum(np.concatenate(powers, axis=1), 1e-12))
    cov = np.stack([np.cov(window) for window in x])
    scale = np.trace(cov, axis1=1, axis2=2)
    if np.any(scale <= 0):
        raise ValueError("Flat EEG window")
    cov /= scale[:, None, None]
    row, col = np.triu_indices(len(CHANNELS))
    return np.concatenate([log_power, cov[:, row, col]], axis=1)


def _cohort(subjects: range) -> Matrix:
    records: list[list[Matrix]] = []
    for subject in subjects:
        pair: list[Matrix] = []
        for run in (1, 2):
            prepare(subject, run)
            pair.append(features(load_replay(subject=subject, run=run)))
        records.append(pair)
    return np.asarray(records)


def _normalize(x: Matrix) -> Matrix:
    norms = np.linalg.norm(x, axis=-1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms == 0):
        raise ValueError("Cannot normalize empty or invalid evidence")
    return x / norms


@dataclass(frozen=True)
class Trials:
    """Rows group repeated attempts by probe subject for resampling."""

    genuine: Matrix
    impostor: Matrix

    def equal_error_rate(self) -> float:
        """Interpolate the empirical FAR and FRR crossing, keeping tied scores together."""
        pos = np.sort(self.genuine.ravel())
        neg = np.sort(self.impostor.ravel())
        thresholds = np.unique(np.r_[pos, neg, np.inf])
        far = 1 - np.searchsorted(neg, thresholds) / neg.size
        frr = np.searchsorted(pos, thresholds) / pos.size
        return float(np.interp(0, frr - far, frr))

    def cutoff(self) -> float:
        """Choose the lowest threshold with empirical FAR at most the calibration target."""
        neg = np.sort(self.impostor.ravel())
        allowed = int(FAR_TARGET * neg.size)
        return float(np.nextafter(neg[-allowed - 1], np.inf))


def trials(cohort: Matrix, pool: int, *, rolling: bool = False) -> Trials:
    """Compare closed-eye probes to open-eye enrollment in the same identity partition."""
    count, runs, windows, width = cohort.shape
    if runs != 2 or count < 2 or pool < 1 or windows % pool:
        raise ValueError("Expected paired runs with complete groups and multiple subjects")
    x = _normalize(cohort)
    templates = _normalize(x[:, 0].mean(axis=1))
    groups = x[:, 1].reshape(count, windows // pool, pool, width)
    if rolling:
        groups = np.lib.stride_tricks.sliding_window_view(x[:, 1], pool, axis=1).swapaxes(
            -1, -2
        )
    probes = _normalize(groups.mean(axis=2))
    scores = probes @ templates.T
    mask = np.eye(count, dtype=bool)
    by_subject = scores.swapaxes(1, 2)
    return Trials(by_subject[mask], by_subject[~mask].reshape(count, -1))


def evaluate(calibration: Matrix, held_out: Matrix) -> dict[str, float]:
    """Fit scaling on calibration enrollment only and freeze each threshold before testing."""
    reference = calibration[:, 0]
    center = reference.mean(axis=(0, 1))
    spread = np.maximum(reference.std(axis=(0, 1)), 1e-8)
    rng = np.random.default_rng(0)
    count = held_out.shape[0]
    resamples = rng.integers(0, count, size=(2000, count))
    results: dict[str, float] = {}
    for pool in (1, 3):
        cutoff = trials((calibration - center) / spread, pool).cutoff()
        test = trials((held_out - center) / spread, pool)
        key = f"baseline_{WINDOW_SECONDS * pool}s_"
        results[key + "eer"] = round(test.equal_error_rate(), 6)
        results[key + "genuine_trials"] = test.genuine.size
        results[key + "impostor_trials"] = test.impostor.size
        for name, failures in (
            ("far", test.impostor >= cutoff),
            ("frr", test.genuine < cutoff),
        ):
            rates = failures.mean(axis=1)
            means = rates[resamples].mean(axis=1)
            results[key + name] = round(float(rates.mean()), 6)
            for bound, q in (("low", 0.025), ("high", 0.975)):
                results[key + name + "_" + bound] = round(float(np.quantile(means, q)), 6)
    return results


def report() -> dict[str, object]:
    """Return counts and aggregate rates only. No subject-level scores leave the process."""
    if set(CALIBRATION) & set(HELD_OUT):
        raise ValueError("Calibration and test identities overlap")
    return {
        "mode": "replay",
        "dataset": "PhysioNet EEGMMIDB 1.0.0",
        "scope": "Exploratory cross-condition pilot, eyes open to eyes closed. No live users.",
        "channels": list(CHANNELS),
        "calibration_subjects": len(CALIBRATION),
        "held_out_subjects": len(HELD_OUT),
        "calibration_far_target": FAR_TARGET,
        "measurements": evaluate(_cohort(CALIBRATION), _cohort(HELD_OUT)),
    }


def main() -> None:
    """Publish only a complete evaluation after all recordings verify."""
    try:
        result = report()
    except (OSError, ValueError, RuntimeError) as exc:
        raise SystemExit(f"EEGMMIDB evaluation failed. {exc}") from exc
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    output = json.dumps(result, allow_nan=False, indent=2) + "\n"
    OUTPUT.write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
