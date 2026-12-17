"""Select both Muse v3 replay readings together, before either enters the encoder."""

from zipfile import ZipFile

import numpy as np

from data import muse
from data.heroic import _select, _source  # pyright: ignore[reportPrivateUsage]
from data.muse import _split, _usable, _windows  # pyright: ignore[reportPrivateUsage]

MIN_CLEAN = 12
_HOP = muse.HZ // 2


def _capture(times: muse.Signal, volts: muse.Signal) -> tuple[muse.Signal, muse.Signal]:
    """Keep the current slot on a failed check. Alternate only after a full clean epoch."""
    starts: list[int] = []
    i = 0
    while i + muse.SAMPLES <= len(times):
        end = i + muse.SAMPLES
        if _windows(times[i:end]) and muse.quality(volts[None, :, i:end]).all():
            starts.append(i)
            # The next slot starts beyond every sample inspected for this slot.
            i = end
        else:
            i += _HOP
    indices = np.asarray(starts, dtype=np.intp)[:, None] + np.arange(muse.SAMPLES)
    epochs = volts.T[indices].transpose(0, 2, 1)
    return epochs[::2], epochs[1::2]


def _read(archive: ZipFile, path: str) -> tuple[muse.Signal, muse.Signal]:
    fixed = _usable(_split(archive, path))
    if min(map(len, fixed)) >= MIN_CLEAN:
        return fixed

    # _split validated the CSV and clock in this verified archive. Discard both
    # fixed sets and return one new pair, never mixing the two sampling grids.
    with archive.open(path) as stream:
        header = stream.readline().decode().strip().split(",")
        columns = [0, *(header.index(ch) for ch in muse.CHANNELS)]
        rows = np.loadtxt(stream, delimiter=",", usecols=columns, ndmin=2)
    return _capture(rows[:, 0], rows[:, 1:].T * 1e-6)


def load(person: int, ordinal: int) -> tuple[muse.Signal, muse.Signal]:
    """Return disjoint A and B in native volts. Short readings stay short."""
    with _source() as (archive, catalog):
        visit = _select(_select(catalog, person), ordinal)
        return _read(archive, visit.path)
