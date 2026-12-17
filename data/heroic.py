"""Chronological Muse 2 rest pairs from HEROIC. See HEROIC.md for protocol and credit."""

import json
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from hashlib import file_digest, sha256
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import BinaryIO
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from numpy.typing import NDArray
from scipy.signal import resample_poly

FILENAME = "public_software_paper_data.zip"
URL = f"https://zenodo.org/api/records/11493897/files/{FILENAME}/content"
CACHE = Path(__file__).parent / "cache" / "heroic"
SIZE = 86_207_990
SHA256 = "f2a54d6ee413aaf5b9ad8027c83f28a1c04384d5e3581c19cc9e4e1c3849be22"
CHANNELS = ("AF7", "AF8", "TP9", "TP10")
SOURCE_HZ = 256
HZ = 160
SECONDS = 4
SAMPLES = SECONDS * SOURCE_HZ
# The recorder timestamps Bluetooth packets. Allow up to 16 source ticks of clock jitter.
MAX_JITTER = 16 / SOURCE_HZ
type Signal = NDArray[np.float64]


def _verify(stream: BinaryIO) -> None:
    if stream.seek(0, 2) != SIZE:
        raise ValueError("HEROIC archive length mismatch")
    stream.seek(0)
    if file_digest(stream, "sha256").hexdigest() != SHA256:
        raise ValueError("HEROIC archive checksum mismatch")
    stream.seek(0)


def _download(path: Path) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / FILENAME
        with urlopen(URL, timeout=120) as src, stage.open("w+b") as out:
            while chunk := src.read(1 << 20):
                if out.tell() + len(chunk) > SIZE:
                    raise ValueError("HEROIC archive length mismatch")
                out.write(chunk)
            _verify(out)
        stage.chmod(0o600)
        stage.replace(path)


@dataclass(frozen=True, repr=False)
class _Visit:
    start: datetime
    path: str
    tasks: tuple[tuple[float, float], ...]


def _visit(metadata: dict, path: str) -> _Visit:
    params = metadata["params"]
    marks = {
        item["name"]: item["mark"]
        for item in metadata["EEG_marks"]["EEG_markers"]
        if item["type"] == "stimulus"
    }
    if params["eeg_device"] != "Muse 2" or (marks.get("closed"), marks.get("open")) != (3, 4):
        raise ValueError("Unexpected HEROIC device or marker mapping")
    tasks = tuple(
        (task["start"], task["end"])
        for task in metadata["task_log"]
        if task["name"] == "eyes_closed_eyes_open"
    )
    if (
        len(tasks) not in (2, 4)
        or not all(0 < end - start <= 65 for start, end in tasks)
        or any(b > c for (_, b), (c, _) in pairwise(tasks))
    ):
        raise ValueError("Unexpected HEROIC rest tasks")
    return _Visit(datetime.strptime(params["timestamp"], "%Y%m%d-%H%M%S"), path, tasks)


def _catalog(archive: ZipFile) -> tuple[tuple[_Visit, ...], ...]:
    """Exclude all folders sharing sessions, then order by local calendar date."""
    folders: dict[str, list[_Visit]] = defaultdict(list)
    sessions: dict[str, set[str]] = defaultdict(set)
    files: dict[tuple[int, int], list[tuple[str, str]]] = defaultdict(list)
    for path in archive.namelist():
        if path.startswith("__MACOSX/") or not path.endswith("/session_info.json"):
            continue
        _, person, _, _, _ = path.split("/")
        info = json.loads(archive.read(path))
        csv = archive.getinfo(path.removesuffix("session_info.json") + "EEG.csv")
        folders[person].append(_visit(info, csv.filename))
        sessions[info["params"]["session_uuid"]].add(person)
        files[csv.CRC, csv.file_size].append((person, csv.filename))

    # Compare SHA-256 for candidate duplicate CSVs even if their UUIDs differ.
    excluded = {p for owners in sessions.values() if len(owners) > 1 for p in owners}
    for group in files.values():
        if len(group) < 2 or all(person in excluded for person, _ in group):
            continue
        hashes: dict[bytes, set[str]] = defaultdict(set)
        for person, path in group:
            hashes[sha256(archive.read(path)).digest()].add(person)
        excluded.update(p for owners in hashes.values() if len(owners) > 1 for p in owners)
    ordered = []
    for person in sorted(folders.keys() - excluded):
        visits = sorted(folders[person], key=lambda v: v.start)
        if len({v.start.date() for v in visits}) != len(visits):
            raise ValueError("Multiple HEROIC recordings on one calendar day")
        ordered.append(tuple(visits))
    return tuple(ordered)


@contextmanager
def _source():
    path = CACHE / FILENAME
    if path.is_symlink():
        raise ValueError("Expected a regular HEROIC archive")
    if not path.exists():
        _download(path)
    with path.open("rb") as stream:
        _verify(stream)
        with ZipFile(stream) as archive:
            yield archive, _catalog(archive)


def _select[T](items: tuple[T, ...], index: int) -> T:
    if type(index) is not int or not 1 <= index <= len(items):
        raise ValueError("Unknown HEROIC participant or visit")
    return items[index - 1]


def participants() -> tuple[int, ...]:
    """Opaque, one-based ordinals for all unambiguous participant folders."""
    with _source() as (_, catalog):
        return tuple(range(1, len(catalog) + 1))


def days(person: int) -> tuple[int, ...]:
    """Elapsed local calendar days since the first recording, in chronological order."""
    with _source() as (_, catalog):
        visits = _select(catalog, person)
        return tuple((v.start.date() - visits[0].start.date()).days for v in visits)


def _intervals(
    times: Signal, markers: Signal, start: float, end: float, code: int
) -> list[int]:
    """Indices of complete 4 s blocks strictly bounded by the condition's observed cues."""
    inside = (times >= start) & (times <= end)
    bounds = np.flatnonzero(inside & (markers == code))
    if len(bounds) < 2:
        return []
    begin, stop = int(bounds[0]), int(bounds[-1]) + 1
    if np.any((markers[begin:stop] != 0) & (markers[begin:stop] != code)):
        raise ValueError("Unexpected event inside a HEROIC rest condition")
    breaks = np.flatnonzero(np.abs(np.diff(times[begin:stop])) > MAX_JITTER) + begin + 1
    windows = []
    for left, right in zip([begin, *breaks], [*breaks, stop]):
        for i in range(left, right - SAMPLES + 1, SAMPLES):
            elapsed = times[i + SAMPLES - 1] - times[i]
            if (
                abs(elapsed - (SAMPLES - 1) / SOURCE_HZ) <= MAX_JITTER
                and inside[i : i + SAMPLES].all()
            ):
                windows.append(i)
    return windows


def _pair(archive: ZipFile, visit: _Visit) -> Signal:
    with archive.open(visit.path) as stream:
        header = stream.readline().decode().strip().split(",")
        if (
            header[0] != "timestamps"
            or header[-1] != "marker"
            or sorted(header[1:-1]) != sorted(CHANNELS)
        ):
            raise ValueError("Unexpected HEROIC channel names")
        columns = [header.index(c) for c in CHANNELS]
        data = np.loadtxt(stream, delimiter=",", ndmin=2)
    if data.shape[1] != len(header) or not np.isfinite(data[:, (0, -1)]).all():
        raise ValueError("Unexpected HEROIC recording format")
    eyes: tuple[list[Signal], list[Signal]] = ([], [])
    limit = (120 // len(visit.tasks)) // SECONDS
    for closed, opened in zip(visit.tasks[::2], visit.tasks[1::2], strict=True):
        open_starts = _intervals(data[:, 0], data[:, -1], *opened, 4)
        closed_starts = _intervals(data[:, 0], data[:, -1], *closed, 3)
        for a, b in zip(open_starts[:limit], closed_starts[:limit]):
            eyes[0].append(data[a : a + SAMPLES, columns].T)
            eyes[1].append(data[b : b + SAMPLES, columns].T)
    if not eyes[0]:
        raise ValueError("No complete paired HEROIC epochs")
    raw = np.asarray(eyes, dtype=np.float64)
    if not np.isfinite(raw).all():
        raise ValueError("Nonfinite HEROIC sample")
    # One FIR per epoch, so splitting the first visit cannot leak samples across the split.
    volts = resample_poly(raw * 1e-6, 5, 8, axis=-1, padtype="reflect")
    return volts.transpose(0, 2, 1, 3).reshape(2, 4, -1)


def load(person: int, ordinal: int) -> Signal:
    """One visit, one-based. Return [open, closed] × 4 × (640 k) volts at 160 Hz."""
    with _source() as (archive, catalog):
        visit = _select(_select(catalog, person), ordinal)
        return _pair(archive, visit)


def durations(person: int) -> tuple[int, ...]:
    """Available seconds per eye condition for each visit, in the order of days()."""
    with _source() as (archive, catalog):
        return tuple(
            _pair(archive, visit).shape[-1] // HZ for visit in _select(catalog, person)
        )


if __name__ == "__main__":
    people = participants()
    times = [durations(person) for person in people]
    print(
        json.dumps(
            {
                "participants": len(people),
                "visits_per_participant": Counter(map(len, times)),
                "seconds_per_condition": Counter(s for visits in times for s in visits),
                "first_visit_seconds": Counter(visits[0] for visits in times),
            },
            indent=2,
            sort_keys=True,
        )
    )
