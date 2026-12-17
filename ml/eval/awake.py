"""Offline comparison of wake screening during an 80-second readiness and review sequence."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np
from noha.alertness import (
    EPOCH,
    MAX_GAIN_RATIO,
    WEARABLE,
    WakeModel,
    distinct_channels,
    features,
)
from noha.encoder import SAMPLE_RATE as HZ
from noha.matching import HOP, PROBE
from numpy.lib.stride_tricks import sliding_window_view

from data import boas, sleep_cassette, universe, universe_wild

REPORT = WEARABLE.parents[1] / "metrics" / "awake-rolling-v2.json"
WIDTH = EPOCH * HZ
SHIFT = EPOCH // HOP
STEPS = 1 + PROBE // HOP
FLOOR = 4.0
SHIFT_FRACTION = 0.75


def decision(margins: np.ndarray, valid: np.ndarray, cutoff: float) -> dict[str, np.ndarray]:
    """Compare complete sequences. No partial decision can authorize a review."""
    if (
        margins.ndim != 1
        or valid.shape != (len(margins) - SHIFT,)
        or valid.dtype.kind != "b"
        or len(margins) < SHIFT + STEPS
        or not np.isfinite(cutoff)
        or cutoff < FLOOR
    ):
        raise ValueError("Expected consecutive scored pairs and the frozen wake cutoff")
    # Columns are preceding and latest 30-second windows, starting 30 seconds apart.
    # Rows advance in two-second hops. Each request has 11 correlated checks.
    pairs = np.column_stack((margins[:-SHIFT], margins[SHIFT:]))
    checks = sliding_window_view(pairs, STEPS, axis=0)
    valid_sequence = sliding_window_view(valid & np.isfinite(pairs).all(axis=1), STEPS).all(
        axis=1
    )
    strict = (checks >= cutoff).all(axis=(1, 2))
    # Experimental only. Preserve both endpoint decisions and require each side
    # independently to sustain the original mean margin across the whole review.
    sustained = _stable(checks, cutoff) & (checks[:, :, (0, -1)] >= cutoff).all(axis=(1, 2))
    return {
        "quality": valid_sequence,
        "strict": valid_sequence & strict,
        "sustained": valid_sequence & sustained,
    }


def _stable(checks: np.ndarray, cutoff: float) -> np.ndarray:
    return (checks >= FLOOR).all(axis=(1, 2)) & (checks.mean(axis=2) >= cutoff).all(axis=1)


def _quality(seconds: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    sd = seconds.std(axis=-1)
    changes = np.abs(np.diff(seconds, axis=-1))
    # Runs of 16 unchanged samples are detectable from the cumulative count of changes.
    counts = np.cumsum(changes > 0, axis=-1, dtype=np.int16)
    frozen = (counts[..., 15] == 0) | (counts[..., 16:] == counts[..., :-16]).any(axis=-1)
    good = (
        (np.abs(seconds).max(axis=-1) < 1e-3)
        & (sd >= 1e-6)
        & (sd <= 250e-6)
        & (changes.max(axis=-1) <= 300e-6)
        & ~frozen
    )
    return good.all(axis=0), sd


def _contact(samples: np.ndarray) -> np.ndarray:
    """Match the monitor's half-second contact hop and the adjacent epoch gain veto."""
    seconds = sliding_window_view(samples, HZ, axis=1)[:, :: HZ // 2]
    # Keep temporary arrays bounded when processing a full night.
    batches = [_quality(seconds[:, i : i + 2048]) for i in range(0, seconds.shape[1], 2048)]
    good = np.concatenate([batch[0] for batch in batches])
    sd = np.concatenate([batch[1] for batch in batches], axis=1)
    valid = sliding_window_view(good, 4 * EPOCH - 1)[:: 2 * HOP].all(axis=1)
    scale = np.median(sliding_window_view(sd[:, ::2], EPOCH, axis=1)[:, ::HOP], axis=-1)
    a, b = scale[:, :-SHIFT], scale[:, SHIFT:]
    return valid & (np.maximum(a, b) <= MAX_GAIN_RATIO * np.minimum(a, b)).all(axis=0)


def _windows(samples: np.ndarray) -> np.ndarray:
    return sliding_window_view(samples, WIDTH, axis=1)[:, :: HOP * HZ].transpose(1, 0, 2)


def _vectors(windows: np.ndarray) -> np.ndarray:
    return np.concatenate(
        [features(windows[i : i + 64, :2], HZ) for i in range(0, len(windows), 64)]
    )


def _scores(vectors: np.ndarray, model: WakeModel) -> tuple[np.ndarray, np.ndarray]:
    z = (vectors - model.mean) / model.scale
    logits = (
        np.tanh(np.clip(z, -4, 4) @ model.hidden[:-1] + model.hidden[-1]) @ model.coefficients
    )
    return logits[:, 0] - np.logaddexp(logits[:, 1], logits[:, 2]), np.max(
        np.abs(z), axis=1
    ) <= 6


def screen(
    samples: np.ndarray, model: WakeModel, offset: np.ndarray | None = None
) -> dict[str, np.ndarray]:
    if (
        samples.ndim != 2
        or samples.shape[0] not in (2, 4)
        or samples.shape[1] < (2 * EPOCH + PROBE) * HZ
        or not np.isfinite(samples).all()
        or not model.wearable
    ):
        raise ValueError("Expected at least 80 s of consecutive headband data")
    windows = _windows(samples)
    valid = np.array([distinct_channels(window) for window in windows])
    vectors = _vectors(windows)
    margins, in_range = _scores(vectors, model)
    valid &= in_range
    pairs = valid[:-SHIFT] & valid[SHIFT:] & _contact(samples)
    result = decision(margins, pairs, model.margin)
    if offset is not None:
        adjusted, supported = _scores(vectors + offset, model)
        # A disagreement with the raw wake direction always vetoes the adjusted model.
        supported &= margins > 0.4
        eligible = pairs & supported[:-SHIFT] & supported[SHIFT:]
        result["aligned"] = decision(adjusted, eligible, model.margin)["sustained"]
        # The original alignment admitted non-wake reviews. The follow-up also
        # requires sustained support from the unmodified input on both windows.
        raw = np.column_stack((margins[:-SHIFT], margins[SHIFT:]))
        checks = sliding_window_view(raw, STEPS, axis=0)
        result["aligned_guarded"] = result["aligned"] & _stable(checks, model.margin)
    return result


def _convert(samples: np.ndarray, rate: int) -> np.ndarray:
    """Use independent half seconds to match the live stream resampling boundaries."""
    from scipy.signal import resample_poly

    channels = samples.shape[0]
    blocks = samples.reshape(channels, -1, rate // 2)
    return resample_poly(blocks, HZ, rate, axis=-1, padtype="line").reshape(channels, -1)


def scored(
    data: np.ndarray,
    labels: np.ndarray,
    rate: int,
    model: WakeModel,
    offset: np.ndarray | None = None,
) -> dict:
    samples = data.transpose(1, 0, 2).reshape(2, -1)
    result = screen(samples if rate == HZ else _convert(samples, rate), model, offset)
    truth = sliding_window_view(np.repeat(labels, SHIFT), 2 * SHIFT + STEPS - 1)
    # Score the last signal bin at readiness and the ten bins ending during review.
    # Do not bridge unscored periods in any of the preceding 60 seconds.
    valid = (truth >= 0).all(axis=1)
    awake = (truth[:, -STEPS:] == 0).all(axis=1)
    counts = {"unscored": int((~valid).sum())}
    for name, group in (("wake", valid & awake), ("nonwake", valid & ~awake)):
        counts[name] = {
            "total": int(group.sum()),
            **{key: int((group & passed).sum()) for key, passed in result.items()},
        }
    return counts


def _samples(rec: universe.Capture) -> np.ndarray:
    n = len(rec.timing)
    data = rec.volts[:, : n * 1024].copy().reshape(4, n, 1024)
    # Keep timing and bad rows in place. Flat invalid blocks fail contact for their
    # entire duration, with no stitching or filter leakage into adjacent blocks.
    blocked = rec.timing | rec.rails | ~np.isfinite(data).all(axis=(0, 2))
    data[:, blocked, :] = 0.0
    return _convert(data, 256)


def spectral_offset(model: WakeModel) -> np.ndarray:
    """Align only the 12 mean log-power bands per channel on the development group."""
    data, labels = boas.load(8)
    windows = _windows(data.transpose(1, 0, 2).reshape(2, -1))
    awake = sliding_window_view(np.repeat(labels, SHIFT) == 0, SHIFT).all(axis=1)
    reference = np.median(_vectors(windows[awake]), axis=0)
    people = []
    for pin in universe.manifest():
        if int(pin.person[3:]) > 111 or not pin.file.endswith("_Lab1.bin"):
            continue
        windows = _windows(_samples(universe.load(pin)))
        vectors = _vectors(windows)
        _, good = _scores(vectors, model)
        good &= (
            _quality(windows.transpose(1, 0, 2).reshape(4, -1, HZ))[0]
            .reshape(-1, EPOCH)
            .all(axis=1)
        )
        if good.sum() > 20:
            people.append(np.median(vectors[good], axis=0))
    if not people:
        raise ValueError("Missing clean Lab1 development data")
    shift = (reference - np.median(people, axis=0)).reshape(2, 3, 14)
    shift[:, 1:] = 0
    shift[:, 0, 12:] = 0
    return SHIFT_FRACTION * shift.ravel()


def visit(rec: universe.Capture, model: WakeModel, offset: np.ndarray) -> dict:
    results = screen(_samples(rec), model, offset)
    return {
        "total": len(results["quality"]),
        **{key: int(values.sum()) for key, values in results.items()},
    }


def transfer(model: WakeModel, offset: np.ndarray) -> dict:
    totals = {"lab_development": Counter(), "lab_reserved": Counter(), "field": Counter()}

    def collect(group: Counter, rec: universe.Capture) -> None:
        counts = visit(rec, model, offset)
        group.update(counts)
        group["visits"] += 1
        for key in ("quality", "strict", "sustained", "aligned", "aligned_guarded"):
            group[key + "_visits"] += int(counts[key] > 0)

    for pin in universe.manifest():
        group = totals["lab_development" if int(pin.person[3:]) <= 111 else "lab_reserved"]
        collect(group, universe.load(pin))
    for _, _, _, wild in universe_wild.pairs():
        collect(totals["field"], wild)
    return {name: dict(summary) for name, summary in totals.items()}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def measure() -> dict:
    model = WakeModel.load()
    offset = spectral_offset(model)
    return {
        "version": "noha/awake-rolling/v2",
        "model_sha256": digest(WEARABLE),
        "boas_sha256": digest(boas.MANIFEST),
        "sleep_cassette_sha256": digest(sleep_cassette.MANIFEST),
        "universe_sha256": digest(universe.MANIFEST),
        "universe_wild_sha256": digest(universe_wild.MANIFEST),
        "hop_seconds": HOP,
        "readiness_seconds": 2 * EPOCH,
        "review_seconds": PROBE,
        "endpoint_margin": model.margin,
        "interior_floor": FLOOR,
        "alignment_fraction": SHIFT_FRACTION,
        "boas_8_calibration": scored(*boas.load(8), HZ, model, offset),
        "sleep_edf_43_transfer": scored(
            *sleep_cassette.load(43), sleep_cassette.RATE, model, offset
        ),
        "universe_unlabeled": transfer(model, offset),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Replace bundled local report")
    parser.add_argument(
        "--evaluate-boas", action="store_true", help="Check all previously reserved BOAS nights"
    )
    args = parser.parse_args()
    if args.evaluate_boas:
        if args.write:
            parser.error("The optional cohort runs separately from the bundled check")
        boas.check_split()
        model = WakeModel.load()
        offset = spectral_offset(model)
        for night in boas.EVALUATE:
            print(night, scored(*boas.load(night), HZ, model, offset), flush=True)
        return
    report = measure()
    if args.write:
        REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    elif report != json.loads(REPORT.read_text()):
        raise SystemExit("Wake measurements differ from the bundled report")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
