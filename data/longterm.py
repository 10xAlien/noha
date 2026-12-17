"""Checksum-pinned, four-position excerpts from OpenNeuro ds007176 v1.0.2."""

import re
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen

import numpy as np
from numpy.typing import NDArray
from scipy.signal import resample_poly

BASE = "https://s3.amazonaws.com/openneuro.org/ds007176/"
MANIFEST = Path(__file__).with_suffix(".sha256")
CACHE = Path(__file__).parent / "cache" / "ds007176"
CHANNELS = ("AF3", "AF4", "TP7", "TP8")
COLUMNS = 60
FRAMES = 60 * 1000
SOURCE_SIZE = FRAMES * COLUMNS * 4
CACHE_SIZE = FRAMES * len(CHANNELS) * 4
CONDITIONS = ("OE", "CE")
# First 16 sorted release IDs with four complete pairs, fixed from file listings.
PEOPLE = (
    "CTR001",
    "CTR006",
    "CTR008",
    "CTR009",
    "CTR010",
    "G2001",
    "G2003",
    "G2004",
    "G2005",
    "G2006",
    "G2007",
    "G2008",
    "G2009",
    "G2011",
    "G2012",
    "G2013",
)


@dataclass(frozen=True)
class Checksums:
    header: str
    source: str
    compact: str


def path_for(person: str, ordinal: int, condition: str) -> str:
    """Map the first through fourth visits in chronological order, preserving V4 labels."""
    if person not in PEOPLE or ordinal not in (1, 2, 3, 4) or condition not in CONDITIONS:
        raise ValueError("Unsupported ds007176 excerpt")
    visit = 4 if ordinal == 4 and person.startswith("CTR") else ordinal - 1
    stem = f"sub-{person}/ses-V{visit}/eeg/sub-{person}_ses-V{visit}"
    return f"{stem}_task-{condition}_eeg.eeg"


def manifest() -> dict[str, Checksums]:
    rows = [line.split() for line in MANIFEST.read_text().splitlines()]
    pins = {path: Checksums(h, s, c) for h, s, c, path in rows}
    expected = {
        path_for(person, ordinal, condition)
        for person in PEOPLE
        for ordinal in (1, 2, 3, 4)
        for condition in CONDITIONS
    }
    if (
        len(rows) != len(expected)
        or set(pins) != expected
        or any(not re.fullmatch("[0-9a-f]{64}", d) for row in rows for d in row[:3])
        or any(len({row[i] for row in rows}) != len(rows) for i in (1, 2))
    ):
        raise ValueError("Expected distinct, complete ds007176 checksum pins")
    return pins


def _indices(header: bytes) -> list[int]:
    fields = dict(
        line.split("=", 1)
        for line in header.decode().splitlines()
        if "=" in line and not line.startswith(";")
    )
    expected = {
        "DataFormat": "BINARY",
        "DataOrientation": "MULTIPLEXED",
        "NumberOfChannels": str(COLUMNS),
        "SamplingInterval": "1000.0",
        "BinaryFormat": "IEEE_FLOAT_32",
    }
    if any(fields.get(k) != v for k, v in expected.items()):
        raise ValueError("Unexpected recording format or sample rate")
    channels = [fields.get(f"Ch{i}", "").split(",") for i in range(1, COLUMNS + 1)]
    names = [row[0] for row in channels]
    if not all(names) or len(set(names)) != COLUMNS:
        raise ValueError("Missing or duplicated channel name")
    selected = [names.index(label) for label in (*CHANNELS, "FCZ")]
    if any(channels[i][1:] != ["", "0.1", "µV"] for i in selected):
        raise ValueError("Unexpected channel unit or resolution")
    return selected


def _compact(raw: bytes, indices: list[int]) -> bytes:
    """Subtract the recorded FCz channel from the four matched positions on each sample."""
    if len(raw) != SOURCE_SIZE:
        raise ValueError("Expected exactly the first minute")
    frames = np.frombuffer(raw, dtype="<f4").reshape(FRAMES, COLUMNS)
    reduced = (frames[:, indices[:4]] - frames[:, indices[4], None]).astype("<f4")
    if not np.isfinite(reduced).all():
        raise ValueError("Nonfinite signal")
    return reduced.tobytes()


def fetch(path: str, size: int | None = None) -> bytes:
    request = Request(BASE + path)
    if size:
        request.add_header("Range", f"bytes=0-{size - 1}")
    for attempt in range(3):
        try:
            with urlopen(request, timeout=90) as response:
                if size and (
                    response.status != 206
                    or not response.headers.get("Content-Range", "").startswith(
                        f"bytes 0-{size - 1}/"
                    )
                ):
                    raise ValueError("Server did not return the requested byte range")
                data = response.read((size or 4096) + 1)
            if (size and len(data) != size) or (not size and len(data) > 4096):
                raise ValueError("Unexpected response length")
            return data
        except OSError:
            if attempt == 2:
                raise
            sleep(attempt + 1)
    raise AssertionError("Unreachable")


def _checked(path: str, pins: Checksums) -> bytes:
    CACHE.mkdir(parents=True, mode=0o700, exist_ok=True)
    dest = CACHE / (Path(path).stem + ".f32")
    if not dest.is_symlink() and dest.is_file() and dest.stat().st_size == CACHE_SIZE:
        saved = dest.read_bytes()
        if sha256(saved).hexdigest() == pins.compact:
            return saved
    header = fetch(path.removesuffix(".eeg") + ".vhdr")
    if sha256(header).hexdigest() != pins.header:
        raise ValueError("Header checksum mismatch")
    indices = _indices(header)
    raw = fetch(path, SOURCE_SIZE)
    if sha256(raw).hexdigest() != pins.source:
        raise ValueError("Source checksum mismatch")
    compact = _compact(raw, indices)
    if sha256(compact).hexdigest() != pins.compact:
        raise ValueError("Reduced data checksum mismatch")
    with TemporaryDirectory(dir=CACHE) as tmp:
        stage = Path(tmp) / dest.name
        stage.write_bytes(compact)
        stage.chmod(0o600)
        stage.replace(dest)
    return compact


def load(person: str, ordinal: int) -> NDArray[np.float64]:
    """Return [open, closed] × 4 channels × 9600 samples at 160 Hz in volts."""
    pins = manifest()
    pair = []
    for condition in CONDITIONS:
        path = path_for(person, ordinal, condition)
        saved = _checked(path, pins[path])
        values = np.frombuffer(saved, dtype="<f4").reshape(FRAMES, 4).T
        pair.append(resample_poly(values.astype(np.float64) * 1e-7, 4, 25, axis=1))
    return np.stack(pair)
