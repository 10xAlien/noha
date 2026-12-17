"""Disjoint Muse 2 readings for the single-date model's 24-epoch floor."""

from zipfile import ZipFile

import numpy as np

from data import heroic, muse, muse_capture

MIN_CLEAN = 24


def read(archive: ZipFile, path: str) -> tuple[muse.Signal, muse.Signal]:
    """Choose the sampling grid once, using only the clock and signal quality."""
    fixed = muse._usable(muse._split(archive, path))
    if min(map(len, fixed)) >= MIN_CLEAN:
        return fixed

    # The fixed split has already validated the schema and timestamps. Discard
    # both slots together before scanning again. No match score enters this step.
    with archive.open(path) as stream:
        header = stream.readline().decode().strip().split(",")
        columns = [0, *(header.index(channel) for channel in muse.CHANNELS)]
        rows = np.loadtxt(stream, delimiter=",", usecols=columns, ndmin=2)
    return muse_capture._capture(rows[:, 0], rows[:, 1:].T * 1e-6)


def load(person: int, ordinal: int) -> tuple[muse.Signal, muse.Signal]:
    with heroic._source() as (archive, catalog):
        visit = heroic._select(heroic._select(catalog, person), ordinal)
        return read(archive, visit.path)
