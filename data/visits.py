"""One minute of eyes-open rest per visit from OpenNeuro ds004148 (CC0)."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

import numpy as np
from numpy.typing import NDArray
from scipy.signal import resample_poly

BASE = "https://s3.amazonaws.com/openneuro.org/ds004148/"
CACHE = Path(__file__).parent / "cache" / "ds004148"
MANIFEST = Path(__file__).with_suffix(".sha256")
CHANNELS = ("AF7", "AF8", "TP9", "TP10")
SIZE = 60 * 500 * 61 * 4


def stem(subject: int, visit: int) -> str:
    """Use sessions 1 and 3. Session 2 is from the same visit as session 1."""
    if subject not in range(1, 61) or visit not in (1, 3):
        raise ValueError("Unknown recording")
    sub = f"sub-{subject:02d}"
    ses = f"ses-session{visit}"
    return f"{sub}/{ses}/eeg/{sub}_{ses}_task-eyesopen_"


def fetch(remote: str, size: int | None = None) -> bytes:
    """Refuse a full recording when requesting only its first minute."""
    request = Request(BASE + remote)
    if size:
        request.add_header("Range", f"bytes=0-{size - 1}")
    with urlopen(request, timeout=90) as response:
        content_range = response.headers.get("Content-Range", "")
        if size and (
            response.status != 206 or not content_range.startswith(f"bytes 0-{size - 1}/")
        ):
            raise ValueError("Missing byte range")
        data = response.read((size or 4096) + 1)
    if size and len(data) != size:
        raise ValueError("Incomplete recording")
    return data


def positions(table: bytes) -> list[int]:
    """Check physical names, units and sample rate before selecting columns."""
    lines = table.decode().splitlines()
    names = [line.split("\t")[0] for line in lines[1:]]
    if (
        len(names) != 61
        or len(set(names)) != 61
        or lines[0] != "name\ttype\tunits\tsampling_frequency"
    ):
        raise ValueError("Unexpected channel table")
    indices = [names.index(name) for name in CHANNELS]
    if any(lines[index + 1].split("\t")[1:] != ["EEG", "uV", "500"] for index in indices):
        raise ValueError("Unexpected units or sampling rate")
    return indices


def load(subject: int, visit: int) -> NDArray[np.float64]:
    """Verify both the channel table and the exact multiplexed float32 prefix."""
    hashes = dict(line.split()[::-1] for line in MANIFEST.read_text().splitlines())
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)

    def checked(suffix: str, size: int | None = None) -> bytes:
        remote = stem(subject, visit) + suffix
        expected = hashes[remote]
        path = CACHE / Path(remote).name
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= (size or 4096):
            contents = path.read_bytes()
            if sha256(contents).hexdigest() == expected:
                return contents
        contents = fetch(remote, size)
        if sha256(contents).hexdigest() != expected:
            raise ValueError(f"Unexpected checksum for {remote}")
        with TemporaryDirectory(dir=CACHE) as temp:
            stage = Path(temp) / path.name
            stage.write_bytes(contents)
            stage.chmod(0o600)
            stage.replace(path)
        return contents

    indices = positions(checked("channels.tsv"))
    raw = np.frombuffer(checked("eeg.eeg", SIZE), dtype="<f4").reshape(60 * 500, 61)
    samples = raw[:, indices].T.astype(np.float64) * 1e-6
    if not np.isfinite(samples).all():
        raise ValueError("Nonfinite signal")
    return resample_poly(samples, 8, 25, axis=1)


def cohort(subjects: range) -> NDArray[np.float64]:
    """Return subject pairs in chronological order, independent of download order."""
    with ThreadPoolExecutor(max_workers=4) as pool:
        return np.array(list(pool.map(lambda s: [load(s, 1), load(s, 3)], subjects)))
