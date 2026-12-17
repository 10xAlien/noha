"""Native full-session HEROIC epochs. See MUSE.md for the split and signal checks."""

from itertools import pairwise
from zipfile import ZipFile

import numpy as np
from numpy.typing import NDArray

from data import heroic

# Reuse the archive verification and visit order from the frozen rest study.
from data.heroic import _select, _source  # pyright: ignore[reportPrivateUsage]

CHANNELS = heroic.CHANNELS
HZ = heroic.SOURCE_HZ
SAMPLES = heroic.SAMPLES
type Signal = NDArray[np.float64]
type Mask = NDArray[np.bool_]
type Reading = tuple[Signal, Mask]


def quality(volts: Signal) -> Mask:
    """Decide independently for each four-second epoch and channel in raw volts."""
    if volts.ndim != 3 or volts.shape[1:] != (4, SAMPLES) or volts.dtype.kind != "f":
        raise ValueError("Expected native Muse epochs in volts")
    plausible = (np.abs(volts) < 950e-6).all(axis=-1)
    # Keep invalid samples out of the reductions. Their channels always fail.
    x = np.where(plausible[..., None], volts, 0.0)
    sd = x.reshape(len(x), 4, SAMPLES // HZ, HZ).std(axis=-1)
    changes = np.abs(np.diff(x, axis=-1))
    flat = np.lib.stride_tricks.sliding_window_view(changes == 0, HZ // 10, axis=-1)
    return (
        plausible
        & ((sd >= 1e-6) & (sd <= 250e-6)).all(axis=-1)
        & (changes.max(axis=-1) <= 300e-6)
        & ~flat.all(axis=-1).any(axis=-1)
    )


def _windows(times: Signal) -> list[int]:
    """Complete native windows in row order. Restart after a clock jump."""
    jumps = np.flatnonzero(np.abs(np.diff(times)) > heroic.MAX_JITTER) + 1
    return [
        i
        for a, b in pairwise([0, *jumps, len(times)])
        for i in range(a, b - SAMPLES + 1, SAMPLES)
        if abs(times[i + SAMPLES - 1] - times[i] - (SAMPLES - 1) / HZ) < heroic.MAX_JITTER
    ]


def _split(archive: ZipFile, path: str) -> tuple[Reading, Reading]:
    with archive.open(path) as stream:
        header = stream.readline().decode().strip().split(",")
        if (
            header[0] != "timestamps"
            or header[-1] != "marker"
            or sorted(header[1:-1]) != sorted(CHANNELS)
        ):
            raise ValueError("Unexpected Muse columns")
        columns = [header.index(ch) for ch in CHANNELS]
        data = np.loadtxt(stream, delimiter=",", ndmin=2)
    if data.shape[1] != len(header) or not np.isfinite(data[:, 0]).all():
        raise ValueError("Invalid Muse timestamps or columns")
    starts = _windows(data[:, 0])
    # Assign balanced sets by recording order before checking any EEG amplitudes.
    paired = np.asarray(starts[: len(starts) // 2 * 2], dtype=np.intp)
    indices = paired[:, None] + np.arange(SAMPLES)
    volts = data[:, columns][indices].transpose(0, 2, 1) * 1e-6
    a, b = volts[::2], volts[1::2]
    return (a, quality(a)), (b, quality(b))


def candidates(person: int, ordinal: int) -> tuple[Reading, Reading]:
    """Interleaved sets A and B. Each holds raw volts [n, 4, 1024] and validity [n, 4]."""
    with _source() as (archive, catalog):
        visit = _select(_select(catalog, person), ordinal)
        return _split(archive, visit.path)


def _usable(parts: tuple[Reading, Reading]) -> tuple[Signal, Signal]:
    (a, a_ok), (b, b_ok) = parts
    return a[a_ok.all(axis=1)], b[b_ok.all(axis=1)]


def load(person: int, ordinal: int) -> tuple[Signal, Signal]:
    """Two disjoint sets of raw volts [n, 4, 1024] with all four channels usable."""
    return _usable(candidates(person, ordinal))


def development() -> list[tuple[Signal, Signal]]:
    """All clean epochs, A followed by B, from visits two and three per participant."""
    with _source() as (archive, catalog):
        if len(catalog) != 12:
            raise ValueError("Expected twelve Muse participants")

        def visit(path: str) -> Signal:
            return np.concatenate(_usable(_split(archive, path)))

        return [
            (visit(_select(visits, 2).path), visit(_select(visits, 3).path))
            for visits in catalog
        ]
