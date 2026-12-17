"""Muse 2 resting intervals from Ahn and Lee, Figshare 30162868.v1. See AHN.md."""

import argparse
import json
import re
import struct
import zlib
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np

from data import muse

URL = "https://ndownloader.figshare.com/files/58088461"
CACHE = Path(__file__).parent / "cache" / "ahn"
SIZE = 400_410_665
TAIL = 262_144
INDEX_SHA256 = "a76efa83c99299a831a14298f31c88fad996ddafc08ef665c4eb8405b90784c3"
MANIFEST_SHA256 = "c82ae37c8e7025f62afb983fdd1d6ab72a6aacb160e106399241091659347250"
_MEMBER = re.compile(r"sourcedata/sub-(\d\d)/sub-\1_task-(BT|EB|MVC|MVO)_acq-Muse2_eeg.edf")
_EVENTS = re.compile(rb"\+(\d+)\x150\x14OVTK_StimulationId_Number_(0[0134])\x14")
type Key = tuple[int, str]


def _range(start: int, count: int) -> bytes:
    end = start + count - 1
    if not 0 <= start <= end < SIZE:
        raise ValueError("Invalid Figshare range")
    request = Request(
        URL, headers={"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                if (
                    response.status != 206
                    or response.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"
                ):
                    raise ValueError("Expected the requested Figshare byte range")
                data = response.read(count + 1)
                if len(data) != count:
                    raise ValueError("Incomplete Figshare range")
                return data
        except (OSError, HTTPException):
            if attempt == 2:
                raise
            sleep(2**attempt)
    raise RuntimeError("Unable to fetch Figshare range")


def _index() -> dict[Key, ZipInfo]:
    tail = _range(SIZE - TAIL, TAIL)
    if sha256(tail).hexdigest() != INDEX_SHA256:
        raise ValueError("Figshare ZIP index checksum mismatch")
    with ZipFile(BytesIO(tail)) as archive:
        entries = {
            (int(match[1]), match[2]): info
            for info in archive.infolist()
            if (match := _MEMBER.fullmatch(info.filename))
        }
    if len(entries) != 102:
        raise ValueError("Unexpected Muse 2 recording count")
    return entries


def _fetch(info: ZipInfo) -> bytes:
    # ZipFile offsets are relative to the verified tail. Allow 1 KiB for the local header.
    offset = SIZE - TAIL + info.header_offset
    if info.compress_type != ZIP_DEFLATED or not 0 < info.file_size <= 700_000:
        raise ValueError("Unexpected source EDF layout")
    block = _range(offset, info.compress_size + 1024)
    name, extra = struct.unpack_from("<HH", block, 26)
    start = 30 + name + extra
    if (
        block[:4] != b"PK\x03\x04"
        or block[30 : 30 + name] != info.filename.encode()
        or start > 1024
    ):
        raise ValueError("Unexpected source ZIP header")
    decoder = zlib.decompressobj(-15)
    raw = decoder.decompress(block[start : start + info.compress_size], info.file_size + 1)
    if not decoder.eof or len(raw) != info.file_size or zlib.crc32(raw) != info.CRC:
        raise ValueError("Invalid source EDF payload")
    return raw


def download() -> None:
    """Retrieve only the Muse 2 source members. Verify the full manifest before publishing."""
    if CACHE.is_symlink():
        raise ValueError("Expected a private directory for the Muse 2 cache")
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
    entries = _index()
    with TemporaryDirectory(dir=CACHE) as tmp:

        def stage(key: Key) -> str:
            name = f"{key[0]:02d}-{key[1]}.edf"
            raw = _fetch(entries[key])
            path = Path(tmp) / name
            path.write_bytes(raw)
            path.chmod(0o600)
            return f"{sha256(raw).hexdigest()}  {name}\n"

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = "".join(pool.map(stage, sorted(entries))).encode()
        if sha256(rows).hexdigest() != MANIFEST_SHA256:
            raise ValueError("Muse 2 source manifest checksum mismatch")
        manifest = Path(tmp) / "sources.sha256"
        manifest.write_bytes(rows)
        manifest.chmod(0o600)
        for path in Path(tmp).glob("*.edf"):
            path.replace(CACHE / path.name)
        manifest.replace(CACHE / manifest.name)


def catalog() -> dict[Key, str]:
    """Map each (source participant number, task) to the pinned raw EDF digest."""
    manifest = CACHE / "sources.sha256"
    if CACHE.is_symlink() or manifest.is_symlink():
        raise ValueError("Expected a private Muse 2 cache")
    if not manifest.is_file():
        raise FileNotFoundError("Run python -m data.ahn --download to install the Muse 2 data")
    rows = manifest.read_bytes()
    if sha256(rows).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Muse 2 source manifest checksum mismatch")
    result: dict[Key, str] = {}
    for row in rows.decode().splitlines():
        digest, name = row.split("  ")
        person, task = name.removesuffix(".edf").split("-")
        result[int(person), task] = digest
    return result


def _rest(raw: bytes) -> muse.Signal:
    """Extract 14 full epochs from the middle 56 seconds of each marked resting interval."""
    ns = int(raw[252:256])
    if (
        ns not in (6, 8)
        or raw[192:197] != b"EDF+C"
        or int(raw[236:244]) != 184
        or int(raw[244:252]) != 1
    ):
        raise ValueError("Unexpected Ahn EDF timing")
    start = 256
    fields: list[list[bytes]] = []
    for width in (16, 80, 8, 8, 8, 8, 8, 80, 8, 32):
        fields.append(
            [raw[i : i + width].strip() for i in range(start, start + width * ns, width)]
        )
        start += width * ns
    if (
        int(raw[184:192]) != start
        or fields[0][:4] != [b"TP9", b"AF7", b"AF8", b"TP10"]
        or fields[0][-1] != b"EDF Annotations"
        or fields[2][:4] != [b""] * 4
        or list(map(int, fields[8])) != [256] * (ns - 1) + [57]
    ):
        raise ValueError("Unexpected Ahn EDF channels")
    lo, hi, dlo, dhi = [
        np.asarray(field[:4], dtype=np.float64)[:, None] for field in fields[3:7]
    ]
    if not (np.all(dlo == -32768) and np.all(dhi == 32767) and np.all(hi > lo)):
        raise ValueError("Invalid Ahn EDF calibration")
    records = np.frombuffer(raw, offset=start, dtype="<i2").reshape(184, (ns - 1) * 256 + 57)
    events = _EVENTS.findall(records[:, -57:].tobytes())
    if events != [(b"1", b"00"), (b"61", b"01"), (b"124", b"03"), (b"184", b"04")]:
        raise ValueError("Unexpected Ahn resting intervals")
    digital = records[:, :1024].reshape(184, 4, 256).transpose(1, 0, 2).reshape(4, -1)
    # The EDF unit label is blank. BlueMuse publishes the physical values in microvolts.
    uv = lo + (digital - dlo) * (hi - lo) / (dhi - dlo)
    volts = uv[[1, 2, 0, 3]] * 1e-6
    return np.concatenate(
        [
            volts[:, t * 256 : (t + 56) * 256].reshape(4, 14, 1024).transpose(1, 0, 2)
            for t in (3, 126)
        ]
    )


def load(person: int, task: str) -> muse.Signal:
    """Clean raw volts [0–28 epochs, AF7/AF8/TP9/TP10, 1024 native samples]."""
    entries = catalog()
    if type(person) is not int or type(task) is not str or (person, task) not in entries:
        raise ValueError("Unknown Ahn participant or task")
    path = CACHE / f"{person:02d}-{task}.edf"
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 700_000:
        raise ValueError("Expected a regular source EDF")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != entries[person, task]:
        raise ValueError("Ahn source EDF checksum mismatch")
    epochs = _rest(raw)
    return epochs[muse.quality(epochs).all(axis=1)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download", action="store_true", help="Fetch the pinned source ranges"
    )
    if parser.parse_args().download:
        download()
    entries = catalog()
    print(
        json.dumps(
            {
                "people": len({person for person, _ in entries}),
                "recordings": len(entries),
                "clean_epochs": sum(len(load(*key)) for key in entries),
            }
        )
    )


if __name__ == "__main__":
    main()
