"""Independently verified minutes of rest from OpenNeuro ds004148 (CC0)."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen

import numpy as np
from numpy.typing import NDArray
from scipy.signal import resample_poly

BASE = "https://s3.amazonaws.com/openneuro.org/ds004148/"
CACHE = Path(__file__).parent / "cache" / "ds004148"
MANIFEST = Path(__file__).with_suffix(".sha256")
CLOSED_MANIFEST = Path(__file__).with_name("visits_closed.sha256")
REPEATS = Path(__file__).with_name("visits_repeat.sha256")
POOLED = Path(__file__).with_name("visits_pooled.sha256")
ENROLLMENT = Path(__file__).with_name("visits_enrollment.sha256")
RETURN = Path(__file__).with_name("visits_return.sha256")
CHANNELS = ("AF7", "AF8", "TP9", "TP10")
CAP_CHANNELS = (
    "Fp1",
    "AF3",
    "AF7",
    "Fz",
    "F1",
    "F3",
    "F5",
    "F7",
    "FC1",
    "FC3",
    "FC5",
    "FT7",
    "Cz",
    "C1",
    "C3",
    "C5",
    "T7",
    "CP1",
    "CP3",
    "CP5",
    "TP7",
    "TP9",
    "Pz",
    "P1",
    "P3",
    "P5",
    "P7",
    "PO3",
    "PO7",
    "Oz",
    "O1",
    "Fpz",
    "Fp2",
    "AF4",
    "AF8",
    "F2",
    "F4",
    "F6",
    "F8",
    "FC2",
    "FC4",
    "FC6",
    "FT8",
    "C2",
    "C4",
    "C6",
    "T8",
    "CPz",
    "CP2",
    "CP4",
    "CP6",
    "TP8",
    "TP10",
    "P2",
    "P4",
    "P6",
    "P8",
    "POz",
    "PO4",
    "PO8",
    "O2",
)
SIZE = 60 * 500 * 61 * 4


def stem(subject: int, visit: int, *, closed: bool = False) -> str:
    """Use sessions 1 and 3. Session 2 is from the same visit as session 1."""
    if subject not in range(1, 61) or visit not in (1, 3):
        raise ValueError("Unknown recording")
    return _prefix(subject, visit, closed)


def _prefix(subject: int, visit: int, closed: bool) -> str:
    sub = f"sub-{subject:02d}"
    ses = f"ses-session{visit}"
    condition = "eyesclosed" if closed else "eyesopen"
    return f"{sub}/{ses}/eeg/{sub}_{ses}_task-{condition}_"


def fetch(remote: str, size: int | None = None, *, start: int = 0) -> bytes:
    """Require the exact byte interval so later probes cannot silently repeat minute one."""
    request = Request(BASE + remote)
    if size:
        request.add_header("Range", f"bytes={start}-{start + size - 1}")
    with urlopen(request, timeout=90) as response:
        content_range = response.headers.get("Content-Range", "")
        if size and (
            response.status != 206
            or not content_range.startswith(f"bytes {start}-{start + size - 1}/")
        ):
            raise ValueError("Missing byte range")
        data = response.read((size or 4096) + 1)
    if size and len(data) != size:
        raise ValueError("Incomplete recording")
    return data


def positions(table: bytes, *, full: bool = False) -> list[int]:
    """Check physical names, units and sample rate before selecting columns."""
    lines = table.decode().splitlines()
    names = [line.split("\t")[0] for line in lines[1:]]
    if (
        len(names) != 61
        or len(set(names)) != 61
        or lines[0] != "name\ttype\tunits\tsampling_frequency"
    ):
        raise ValueError("Unexpected channel table")
    indices = [names.index(name) for name in (CAP_CHANNELS if full else CHANNELS)]
    if any(lines[index + 1].split("\t")[1:] != ["EEG", "uV", "500"] for index in indices):
        raise ValueError("Unexpected units or sampling rate")
    return indices


def load(
    subject: int, visit: int, *, full: bool = False, closed: bool = False
) -> NDArray[np.float64]:
    """Verify both the channel table and the exact multiplexed float32 prefix."""
    return _minute(stem(subject, visit, closed=closed), 1, full, closed)


def repeat(
    subject: int, session: int, minute: int, *, full: bool = False, closed: bool = False
) -> NDArray[np.float64]:
    """Expose day-one enrollment and later minutes of session 3 by split."""
    if subject in range(33, 61) and session in (1, 2) and minute == 2:
        return _minute(
            _prefix(subject, session, closed), minute, full, closed, extra=ENROLLMENT
        )
    if not 33 <= subject <= 60 or not (
        (session == 2 and minute == 1)
        or (session == 3 and minute == 2)
        or (session == 3 and minute in (3, 4, 5) and subject >= 45)
    ):
        raise ValueError("Unsupported follow-up recording")
    return _minute(
        _prefix(subject, session, closed),
        minute,
        full,
        closed,
        extra=POOLED if session == 3 and subject <= 44 else (RETURN if minute > 3 else REPEATS),
    )


def _verified_source(
    prefix: str, minute: int, closed: bool, extra: Path | None
) -> tuple[bytes, bytes]:
    manifest = CLOSED_MANIFEST if closed else MANIFEST
    hashes = dict(line.split()[::-1] for line in manifest.read_text().splitlines())
    if extra:
        hashes.update(line.split()[::-1] for line in extra.read_text().splitlines())
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)

    def checked(suffix: str, size: int | None = None) -> bytes:
        remote = prefix + suffix
        name = remote + (f".m{minute}" if size and minute > 1 else "")
        expected = hashes[name]
        path = CACHE / Path(name).name
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= (size or 4096):
            contents = path.read_bytes()
            if sha256(contents).hexdigest() == expected:
                return contents
        for attempt in range(3):
            try:
                contents = (
                    fetch(remote, size, start=(minute - 1) * size)
                    if size and minute > 1
                    else fetch(remote, size)
                )
                break
            except OSError:
                if attempt == 2:
                    raise
                sleep(attempt + 1)
        if sha256(contents).hexdigest() != expected:
            raise ValueError(f"Unexpected checksum for {name}")
        with TemporaryDirectory(dir=CACHE) as temp:
            stage = Path(temp) / path.name
            stage.write_bytes(contents)
            stage.chmod(0o600)
            stage.replace(path)
        return contents

    return checked("channels.tsv"), checked("eeg.eeg", SIZE)


def prepare_return(minutes: tuple[int, ...]) -> None:
    """Cache authenticated bytes without decoding or embedding future probe data."""
    if not minutes or not set(minutes).issubset(range(1, 6)):
        raise ValueError("Invalid return minutes")

    def prepare(person: int) -> None:
        for minute in minutes:
            extra = None if minute == 1 else (REPEATS if minute < 4 else RETURN)
            for closed in (False, True):
                _verified_source(stem(person, 3, closed=closed), minute, closed, extra)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(prepare, range(45, 61)))


def _minute(
    prefix: str, minute: int, full: bool, closed: bool, *, extra: Path | None = None
) -> NDArray[np.float64]:
    table, contents = _verified_source(prefix, minute, closed, extra)
    indices = positions(table, full=full)
    raw = np.frombuffer(contents, dtype="<f4").reshape(60 * 500, 61)
    samples = raw[:, indices].T.astype(np.float64) * 1e-6
    if not np.isfinite(samples).all():
        raise ValueError("Nonfinite signal")
    return resample_poly(samples, 8, 25, axis=1)


def cohort(subjects: range, *, full: bool = False, closed: bool = False) -> NDArray[np.float64]:
    """Return subject pairs in chronological order, independent of download order."""
    with ThreadPoolExecutor(max_workers=4) as pool:

        def pair(subject: int) -> list[NDArray[np.float64]]:
            return [load(subject, v, full=full, closed=closed) for v in (1, 3)]

        return np.array(list(pool.map(pair, subjects)))
