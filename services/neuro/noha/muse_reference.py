"""Verified disk cache for the 28 public Muse v7 development visits."""

import os
import stat
from hashlib import sha256
from struct import Struct

import numpy as np

from ml.eval.muse_v7 import Visits, _development, _panel  # pyright: ignore[reportPrivateUsage]

from . import muse_field, muse_v7

_DIRECTORY = muse_field.ROOT / ".cache"
_FILE = "muse-v7-public.bin"
# SHA-256 of the complete, ordered summaries from the pinned _development() reader.
# Independent of vault state, selected wearer and probe.
_DIGEST = "b2efeede4d55687a11828303e77a11494d81e6e8975cab7c215ebad7e3070efb"
_HEADER = Struct("<HB")
_SHAPE = (2, 4, 18, 56)
_COUNT = 2 * 4 * 18 * 56
_STRIDE = _HEADER.size + _COUNT * 8
_SIZE = 28 * _STRIDE


def _verified(raw: bytes) -> bool:
    return len(raw) == _SIZE and sha256(raw).hexdigest() == _DIGEST


def _encode(visits: Visits) -> bytes:
    # The reference selector already skips visits with an incomplete pair.
    return b"".join(
        _HEADER.pack(i, day)
        + a.astype("<f8", copy=False).tobytes()
        + b.astype("<f8", copy=False).tobytes()
        for (i, day), (a, b) in sorted(visits.items())
        if a is not None and b is not None
    )


def _read(directory: int) -> Visits | None:
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(_FILE, flags, dir_fd=directory), "rb") as stream:
        meta = os.fstat(stream.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size != _SIZE:
            return None
        raw = stream.read(_SIZE + 1)
    if not _verified(raw):
        return None
    visits: Visits = {}
    for start in range(0, _SIZE, _STRIDE):
        i, day = _HEADER.unpack_from(raw, start)
        # Views on immutable bytes keep the exact float64 samples read-only.
        rows = np.frombuffer(raw, "<f8", _COUNT, start + _HEADER.size).reshape(_SHAPE)
        visits[i, day] = (rows[0], rows[1])
    return visits


def _load() -> Visits:
    try:
        _DIRECTORY.mkdir(mode=0o700, exist_ok=True)
        directory = os.open(_DIRECTORY, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        return _development()
    try:
        try:
            cached = _read(directory)
        except FileNotFoundError:
            # Only publish an exact byte match. Other numerical backends can
            # continue using the in-memory results from their verified sources.
            source = _development()
            raw = _encode(source)
            if _verified(raw):
                flags = os.O_WRONLY | os.O_EXCL | os.O_CREAT | os.O_NOFOLLOW
                try:
                    with os.fdopen(os.open(_FILE, flags, 0o600, dir_fd=directory), "wb") as f:
                        f.write(raw)
                except OSError:
                    # A read-only directory or another process winning the race
                    # does not change the verified in-memory calibration.
                    pass
            return source
        except OSError:
            cached = None
        return cached if cached is not None else _development()
    finally:
        os.close(directory)


def references(owner: int) -> list[muse_v7.Pair]:
    if type(owner) is not int or owner not in muse_field.PEOPLE:
        raise ValueError("Unknown Muse S field enrollment")
    return _panel(_load(), owner)
