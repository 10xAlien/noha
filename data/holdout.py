"""Remaining 13 complete OpenNeuro ds007176 records, separate from the first 16."""

import re
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from scipy.signal import resample_poly

from data import longterm

MANIFEST = Path(__file__).with_suffix(".sha256")
# The suffix of the lexically ordered public roster with four paired visits.
PEOPLE = (
    "G2017",
    "G2019",
    "G2020",
    "G2021",
    "G2022",
    "G2023",
    "G2024",
    "G2026",
    "G2028",
    "G2030",
    "G2033",
    "G2034",
    "G2035",
)


def path_for(person: str, ordinal: int, condition: str) -> str:
    if (
        person not in PEOPLE
        or ordinal not in (1, 2, 3, 4)
        or condition not in longterm.CONDITIONS
    ):
        raise ValueError("Unsupported ds007176 holdout excerpt")
    session = f"ses-V{ordinal - 1}"
    return f"sub-{person}/{session}/eeg/sub-{person}_{session}_task-{condition}_eeg.eeg"


def manifest() -> dict[str, longterm.Checksums]:
    """Require disjoint participants, source prefixes and rereferenced signals."""
    if len(set(PEOPLE)) != 13 or len(PEOPLE) != 13 or set(PEOPLE).intersection(longterm.PEOPLE):
        raise ValueError("Invalid holdout partition")
    development = longterm.manifest()
    rows = [line.split() for line in MANIFEST.read_text().splitlines()]
    pins = {path: longterm.Checksums(h, s, c) for h, s, c, path in rows}
    expected = {
        path_for(person, ordinal, condition)
        for person in PEOPLE
        for ordinal in (1, 2, 3, 4)
        for condition in longterm.CONDITIONS
    }
    both = [*development.values(), *pins.values()]
    if (
        len(rows) != len(expected)
        or set(pins) != expected
        or any(not re.fullmatch("[0-9a-f]{64}", d) for row in rows for d in row[:3])
        or len({pin.source for pin in both}) != 232
        or len({pin.compact for pin in both}) != 232
    ):
        raise ValueError("Missing, repeated or overlapping ds007176 recordings")
    return pins


def load(person: str, ordinal: int) -> NDArray[np.float64]:
    """Same channel mapping, FCz reference, volts and 160 Hz as the first cohort."""
    pins = manifest()
    pair = []
    for condition in longterm.CONDITIONS:
        path = path_for(person, ordinal, condition)
        saved = longterm._checked(path, pins[path])
        values = np.frombuffer(saved, dtype="<f4").reshape(longterm.FRAMES, 4).T
        pair.append(resample_poly(values.astype(np.float64) * 1e-7, 4, 25, axis=1))
    return np.stack(pair)
