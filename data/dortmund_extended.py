"""Dortmund participants 41–64 in the frozen order, with two-minute enrollment."""

import argparse
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.typing import NDArray

from data import dortmund as source

# Share the original EDF decoding functions without changing the frozen study source.
from data.dortmund import _compact, _layout, _roster, _table  # pyright: ignore[reportPrivateUsage]

MANIFEST = Path(__file__).with_suffix(".sha256")
CACHE = Path(__file__).parent / "cache" / "dortmund_extended"
SIDECARS = "878963ae5e6e7e2bc028609ad5f648de44ca43576bf8f1809b510551c5b86ada"
PEOPLE = (
    "sub-467",
    "sub-391",
    "sub-160",
    "sub-543",
    "sub-028",
    "sub-475",
    "sub-147",
    "sub-498",
    "sub-516",
    "sub-073",
    "sub-570",
    "sub-347",
    "sub-502",
    "sub-235",
    "sub-308",
    "sub-217",
    "sub-124",
    "sub-367",
    "sub-563",
    "sub-545",
    "sub-559",
    "sub-038",
    "sub-505",
    "sub-465",
)


def path_for(person: str, ordinal: int, condition: str) -> str:
    if (
        person not in PEOPLE
        or type(ordinal) is not int
        or ordinal not in range(1, 5)
        or condition not in source.CONDITIONS
    ):
        raise ValueError("Unsupported extended Dortmund excerpt")
    visit, timing = source.VISITS[ordinal - 1]
    stem = f"{person}/ses-{visit}/eeg/{person}_ses-{visit}"
    return f"{stem}_task-{condition}_acq-{timing}_eeg.edf"


def _paths() -> dict[str, int]:
    """The value is the number of complete minutes after the first 60 seconds."""
    return {
        path_for(person, ordinal, condition): 2 if ordinal <= 2 else 1
        for person in PEOPLE
        for ordinal in range(1, 5)
        for condition in source.CONDITIONS
    }


def manifest() -> dict[str, source.Checksums]:
    rows = [line.split() for line in MANIFEST.read_text().splitlines()]
    pins = {path: source.Checksums(h, s, c) for h, s, c, path in rows}
    both = [*source.manifest().values(), *pins.values()]
    if (
        len(rows) != 192
        or len(set(PEOPLE)) != 24
        or set(PEOPLE).intersection(source.PEOPLE)
        or set(pins) != set(_paths())
        or any(not re.fullmatch("[0-9a-f]{64}", d) for row in rows for d in row[:3])
        or len({p.source for p in both}) != 512
        or len({p.compact for p in both}) != 512
    ):
        raise ValueError("Missing, duplicated or overlapping Dortmund excerpts")
    return pins


def _selection(raw: bytes) -> tuple[str, ...]:
    if _roster(raw) != source.PEOPLE:
        raise ValueError("Original Dortmund roster changed")
    eligible = [
        row["participant_id"]
        for row in _table(raw)
        if row["session1"] == row["session2"] == "yes"
        and row["late_ses1"] == row["late_ses2"] == "0"
    ]
    return tuple(sorted(eligible, key=lambda p: sha256(p.encode()).digest())[40:64])


def audit() -> dict[int, int]:
    """Reproduce the selection and check recording years and intervals without EEG."""
    paths = _paths()
    names = ["participants.tsv", "dataset_description.json", "participants.json"]
    names.extend(f"{p}/{p}_sessions.tsv" for p in PEOPLE)
    for path in paths:
        stem = path.removesuffix("eeg.edf")
        names.extend((stem + "eeg.json", stem + "events.tsv"))
    with ThreadPoolExecutor(max_workers=6) as pool:
        files = dict(zip(names, pool.map(source.fetch, names), strict=True))
    digest = sha256()
    for name, body in sorted(files.items()):
        digest.update(f"{sha256(body).hexdigest()}  {name}\n".encode())
    if digest.hexdigest() != SIDECARS or _selection(files["participants.tsv"]) != PEOPLE:
        raise ValueError("Extended Dortmund metadata or roster changed")
    gaps: Counter[int] = Counter()
    for person in PEOPLE:
        first, later = _table(files[f"{person}/{person}_sessions.tsv"])
        gap = int(later["recording_year"]) - int(first["recording_year"])
        if gap <= 0 or (first["session_id"], later["session_id"]) != ("ses-1", "ses-2"):
            raise ValueError("Expected sessions in increasing calendar years")
        gaps[gap] += 1
    for path, minutes in paths.items():
        stem = path.removesuffix("eeg.edf")
        meta = json.loads(files[stem + "eeg.json"])
        if (
            meta["EEGReference"] != "FCz"
            or meta["SamplingFrequency"] != source.RATE
            or meta["EEGChannelCount"] != source.SIGNALS - 1
            or meta["RecordingType"] != "continuous"
            or meta["RecordingDuration"] < 60 * (1 + minutes)
        ):
            raise ValueError("Unexpected recording protocol or duration")
        for event in _table(files[stem + "events.tsv"]):
            duration = 0 if event["duration"] == "n/a" else float(event["duration"])
            if not 0 <= float(event["onset"]) + duration < 60:
                raise ValueError("Unexpected event after startup")
    return dict(gaps)


def _dest(path: str) -> Path:
    return CACHE / (Path(path).stem + ".f32")


def _checked(path: str, minutes: int, pins: source.Checksums) -> bytes:
    dest = _dest(path)
    if (
        not dest.is_symlink()
        and dest.is_file()
        and dest.stat().st_size == minutes * source.COMPACT
    ):
        saved = dest.read_bytes()
        if sha256(saved).hexdigest() == pins.compact:
            return saved
    header = source.fetch(path, 0, source.HEADER)
    if sha256(header).hexdigest() != pins.header:
        raise ValueError("EDF header checksum mismatch")
    _layout(header)
    records = int(header[236:244])
    if records < 60 * (1 + minutes):
        raise ValueError("Recording too short for the locked interval")
    total = source.HEADER + records * source.RECORD
    raw = source.fetch(path, source.START, minutes * source.LENGTH, total)
    if sha256(raw).hexdigest() != pins.source:
        raise ValueError("EDF source checksum mismatch")
    # Keep the anti-alias filter inside each minute, exactly as in the public replay.
    compact = b"".join(
        _compact(header, raw[start : start + source.LENGTH])
        for start in range(0, minutes * source.LENGTH, source.LENGTH)
    )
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
    """Return eyes open then closed, four channels, 120 or 60 seconds at 160 Hz in volts."""
    paths = [path_for(person, ordinal, c) for c in source.CONDITIONS]
    minutes = 2 if ordinal <= 2 else 1
    pins = manifest()
    raw = b"".join(_checked(path, minutes, pins[path]) for path in paths)
    pair = np.frombuffer(raw, dtype="<f4").reshape(2, minutes, 4, source.SAMPLES)
    return pair.transpose(0, 2, 1, 3).reshape(2, 4, -1).astype(np.float64)


def prepare() -> None:
    pins = manifest()

    def check(item: tuple[str, int]) -> None:
        path, minutes = item
        _checked(path, minutes, pins[path])

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(check, _paths().items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", action="store_true", help="Verify metadata only")
    if parser.parse_args().audit:
        print("Recording-year differences and participant counts", audit())
    else:
        prepare()
        print("Verified 192 extended Dortmund excerpts")
