"""Pinned eyes-open and eyes-closed recordings from OpenNeuro ds005385 v1.0.3."""

import argparse
import csv
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen

import numpy as np
from numpy.typing import NDArray
from scipy.signal import resample_poly  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

BASE = "https://s3.amazonaws.com/openneuro.org/ds005385/"
MANIFEST = Path(__file__).with_suffix(".sha256")
CACHE = Path(__file__).parent / "cache" / "dortmund"
CHANNELS = ("AF7", "AF8", "TP9", "TP10")
CONDITIONS = ("EyesOpen", "EyesClosed")
VISITS = ((1, "pre"), (1, "post"), (2, "pre"), (2, "post"))
# First 40 eligible public IDs ordered by SHA-256 before retrieving any EEG excerpts.
PEOPLE = (
    "sub-404",
    "sub-481",
    "sub-225",
    "sub-139",
    "sub-555",
    "sub-046",
    "sub-411",
    "sub-211",
    "sub-060",
    "sub-111",
    "sub-288",
    "sub-436",
    "sub-001",
    "sub-263",
    "sub-096",
    "sub-334",
    "sub-190",
    "sub-418",
    "sub-216",
    "sub-455",
    "sub-368",
    "sub-129",
    "sub-282",
    "sub-536",
    "sub-520",
    "sub-137",
    "sub-277",
    "sub-534",
    "sub-080",
    "sub-473",
    "sub-267",
    "sub-599",
    "sub-241",
    "sub-109",
    "sub-353",
    "sub-552",
    "sub-394",
    "sub-489",
    "sub-510",
    "sub-576",
)
DEVELOPMENT, VALIDATION = PEOPLE[:16], PEOPLE[16:]
RATE = 1000
SIGNALS = 65
HEADER = 256 * (1 + SIGNALS)
RECORD = RATE * SIGNALS * 2
START = HEADER + 60 * RECORD
LENGTH = 60 * RECORD
SAMPLES = 60 * 160
COMPACT = len(CHANNELS) * SAMPLES * 4
SIDECARS = "119a7e34e856398d85f5cfc1fd2bdc13048f170a0a0298fadcc91a9e02c73c52"


def path_for(person: str, ordinal: int, condition: str) -> str:
    if person not in PEOPLE or ordinal not in (1, 2, 3, 4) or condition not in CONDITIONS:
        raise ValueError("Unsupported Dortmund excerpt")
    visit, timing = VISITS[ordinal - 1]
    stem = f"{person}/ses-{visit}/eeg/{person}_ses-{visit}"
    return f"{stem}_task-{condition}_acq-{timing}_eeg.edf"


def _paths() -> list[str]:
    return [
        path_for(person, ordinal, condition)
        for person in PEOPLE
        for ordinal in (1, 2, 3, 4)
        for condition in CONDITIONS
    ]


@dataclass(frozen=True)
class Checksums:
    header: str
    source: str
    compact: str


def manifest() -> dict[str, Checksums]:
    rows = [row.split() for row in MANIFEST.read_text().splitlines()]
    pins = {path: Checksums(h, s, c) for h, s, c, path in rows}
    if (
        len(rows) != 320
        or set(pins) != set(_paths())
        or any(not re.fullmatch("[0-9a-f]{64}", d) for row in rows for d in row[:3])
        or any(len({row[i] for row in rows}) != len(rows) for i in (1, 2))
    ):
        raise ValueError("Missing or repeated Dortmund excerpts")
    return pins


def fetch(path: str, start: int = 0, length: int = 0, total: int = 0) -> bytes:
    """Read bounded sidecars or one exact EDF byte range."""
    request = Request(BASE + path)
    end = start + length - 1
    if length:
        request.add_header("Range", f"bytes={start}-{end}")
    for attempt in range(3):
        try:
            with urlopen(request, timeout=90) as response:
                if length:
                    span = response.headers.get("Content-Range", "")
                    match = re.fullmatch(rf"bytes {start}-{end}/([0-9]+)", span)
                    if (
                        response.status != 206
                        or not match
                        or int(match[1]) <= end
                        or (total and int(match[1]) != total)
                    ):
                        raise ValueError("Incorrect EDF byte range")
                elif response.status != 200:
                    raise ValueError("Unexpected metadata response")
                data = response.read((length or 65536) + 1)
            if (length and len(data) != length) or (not length and len(data) > 65536):
                raise ValueError("Unexpected response length")
            return data
        except (OSError, HTTPException):
            if attempt == 2:
                raise
            sleep(2**attempt)
    raise AssertionError("Unreachable")


def _table(raw: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(raw.decode()), delimiter="\t"))


def _roster(raw: bytes) -> tuple[str, ...]:
    rows = _table(raw)
    both = [r for r in rows if r["session1"] == r["session2"] == "yes"]
    eligible = [r["participant_id"] for r in both if r["late_ses1"] == r["late_ses2"] == "0"]
    if (len(rows), len(both), len(eligible), len(set(eligible))) != (608, 208, 173, 173):
        raise ValueError("Unexpected number of eligible Dortmund participants")
    return tuple(sorted(eligible, key=lambda p: sha256(p.encode()).digest())[:40])


def audit() -> dict[int, int]:
    """Recheck the roster, visit years, recording metadata and event files without EEG."""
    names = ["participants.tsv", "participants.json", "dataset_description.json"]
    names.extend(f"{p}/{p}_sessions.tsv" for p in PEOPLE)
    for path in _paths():
        stem = path.removesuffix("eeg.edf")
        names.extend([stem + "eeg.json", stem + "events.tsv"])
    with ThreadPoolExecutor(max_workers=6) as pool:
        files = dict(zip(names, pool.map(fetch, names), strict=True))
    digest = sha256()
    for name, body in sorted(files.items()):
        digest.update(f"{sha256(body).hexdigest()}  {name}\n".encode())
    if digest.hexdigest() != SIDECARS or _roster(files["participants.tsv"]) != PEOPLE:
        raise ValueError("Dortmund metadata or roster changed")
    gaps: dict[int, int] = {}
    for person in PEOPLE:
        first, later = _table(files[f"{person}/{person}_sessions.tsv"])
        gap = int(later["recording_year"]) - int(first["recording_year"])
        if gap <= 0 or (first["session_id"], later["session_id"]) != ("ses-1", "ses-2"):
            raise ValueError("Expected sessions in increasing calendar years")
        gaps[gap] = gaps.get(gap, 0) + 1
    for path in _paths():
        stem = path.removesuffix("eeg.edf")
        metadata = json.loads(files[stem + "eeg.json"])
        if (
            metadata["EEGReference"] != "FCz"
            or metadata["SamplingFrequency"] != RATE
            or metadata["EEGChannelCount"] != SIGNALS - 1
            or metadata["RecordingType"] != "continuous"
            or metadata["RecordingDuration"] < 120
        ):
            raise ValueError("Unexpected Dortmund measurement protocol")
        for event in _table(files[stem + "events.tsv"]):
            # The release labels onsets in ms. Even read as seconds, all precede [60, 120).
            duration = 0 if event["duration"] == "n/a" else float(event["duration"])
            if not 0 <= float(event["onset"]) + duration < 60:
                raise ValueError("Event in or after Dortmund excerpt")
    return gaps


def _layout(header: bytes) -> tuple[list[int], NDArray[np.float64], NDArray[np.float64]]:
    """Validate fixed EDF layout and compute the per-channel digital-to-volts transform."""
    if (
        len(header) != HEADER
        or header[:8].strip() != b"0"
        or int(header[184:192]) != HEADER
        or header[192:236].strip()
        or int(header[236:244]) < 120
        or float(header[244:252]) != 1
        or int(header[252:256]) != SIGNALS
    ):
        raise ValueError("Unexpected EDF record layout")

    def fields(offset: int, width: int) -> list[bytes]:
        first = 256 + SIGNALS * offset
        return [
            header[pos : pos + width].strip()
            for pos in range(first, first + SIGNALS * width, width)
        ]

    labels = fields(0, 16)
    if not all(labels) or len(set(labels)) != SIGNALS or labels[-1] != b"Status":
        raise ValueError("Unexpected or duplicate EDF labels")
    indices = [labels.index(label.encode()) for label in CHANNELS]
    units = fields(96, 8)
    if any(units[i] != b"uV" for i in indices) or any(int(n) != RATE for n in fields(216, 8)):
        raise ValueError("Unexpected EDF units or sampling rate")

    def limits(offset: int) -> NDArray[np.float64]:
        return np.asarray(fields(offset, 8), dtype=np.float64)[indices]

    lo, hi, dmin, dmax = (limits(i) for i in (104, 112, 120, 128))
    if not (
        np.isfinite(lo).all()
        and np.isfinite(hi).all()
        and (hi > lo).all()
        and (dmin == -32768).all()
        and (dmax == 32767).all()
    ):
        raise ValueError("Invalid EDF calibration")
    scale = (hi - lo) * 1e-6 / (dmax - dmin)
    return indices, scale, lo * 1e-6 - dmin * scale


def _compact(header: bytes, raw: bytes) -> bytes:
    if len(raw) != LENGTH:
        raise ValueError("Expected sixty complete EDF records")
    indices, scale, offset = _layout(header)
    rows = np.frombuffer(raw, dtype="<i2").reshape(60, SIGNALS, RATE)
    channels = rows[:, indices, :].transpose(1, 0, 2).reshape(len(indices), -1)
    volts = channels * scale[:, None] + offset[:, None]
    compact = resample_poly(volts, 4, 25, axis=1).astype("<f4")
    if not np.isfinite(compact).all():
        raise ValueError("Invalid reduced signal")
    return compact.tobytes()


def _dest(path: str) -> Path:
    return CACHE / (Path(path).stem + ".f32")


def _checked(path: str, pins: Checksums) -> bytes:
    dest = _dest(path)
    if not dest.is_symlink() and dest.is_file() and dest.stat().st_size == COMPACT:
        saved = dest.read_bytes()
        if sha256(saved).hexdigest() == pins.compact:
            return saved
    header = fetch(path, 0, HEADER)
    if sha256(header).hexdigest() != pins.header:
        raise ValueError("EDF header checksum mismatch")
    _layout(header)
    raw = fetch(path, START, LENGTH, HEADER + int(header[236:244]) * RECORD)
    if sha256(raw).hexdigest() != pins.source:
        raise ValueError("EDF source checksum mismatch")
    compact = _compact(header, raw)
    if sha256(compact).hexdigest() != pins.compact:
        raise ValueError("Resampled data checksum mismatch")
    CACHE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with TemporaryDirectory(dir=CACHE) as temp:
        stage = Path(temp) / "record"
        stage.write_bytes(compact)
        stage.chmod(0o600)
        stage.replace(dest)
    return compact


def load(person: str, ordinal: int) -> NDArray[np.float64]:
    """Return [open, closed] × [AF7, AF8, TP9, TP10] × 9600 samples, 160 Hz, volts."""
    paths = [path_for(person, ordinal, condition) for condition in CONDITIONS]
    pins = manifest()
    data = b"".join(_checked(path, pins[path]) for path in paths)
    return np.frombuffer(data, dtype="<f4").reshape(2, 4, SAMPLES).astype(np.float64)


def prepare() -> None:
    """Fetch and verify only the missing or damaged excerpts in the frozen roster."""
    pins = manifest()

    def check(path: str) -> None:
        _checked(path, pins[path])

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(check, _paths()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", action="store_true", help="Verify metadata only")
    if parser.parse_args().audit:
        print("Recording-year differences and participant counts", audit())
    else:
        prepare()
        print("Verified 320 Dortmund excerpts")
