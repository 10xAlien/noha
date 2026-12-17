"""Offline UNIVERSE Muse S replay. The cohort fit sees Lab1 signals only."""

import json
import os
from hashlib import sha256
from pathlib import Path
from threading import Lock

from data import muse, universe, universe_wild
from data.universe import _capture, _rows  # pyright: ignore[reportPrivateUsage]
from data.universe_wild import _local, _sources  # pyright: ignore[reportPrivateUsage]

from . import muse_v6_guard as muse_v6
from .encoder import Matrix

PEOPLE = universe_wild.PEOPLE
DEFAULT = 117
CUTOFF = muse_v6.CUTOFF
MIN_CLEAN = muse_v6.MIN_CLEAN
ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "ml/models/muse-v6.json"
MANIFEST_SHA256 = "b579c3908c55cbd3715f4a2258a429b36c99647beff9db75a40936b615317142"
GUARD_SHA256 = "a2fe6ab08033a44d54f90517d511b3296e9732b3c9ace1d19f0a386d34d17d3c"
type Pair = tuple[Matrix, Matrix]
type Encoder = muse_v6.base.OneDayMuse


def enabled() -> bool:
    """Refuse ambiguous settings before the demo selects any recording loader."""
    flag = os.getenv("NOHA_MUSE_V6", "0")
    seventh = os.getenv("NOHA_MUSE_V7", "0")
    if seventh not in ("0", "1") or (seventh == "1" and flag != "0"):
        raise ValueError("Choose exactly one offline Muse S profile, v6 or v7.")
    if flag == "0" and seventh == "0":
        return False
    if flag != "1" and seventh != "1":
        raise ValueError("Set NOHA_MUSE_V6 to 0 or 1.")
    if (
        os.getenv("NOHA_MUSE") != "1"
        or os.getenv("NOHA_TESTNET") != "0"
        or os.getenv("NOHA_OFFLINE", "1") != "1"
        or os.getenv("NOHA_MUSE_V4", "0") != "0"
        or os.getenv("NOHA_MUSE_V5", "0") != "0"
        or "NOHA_RECORDINGS" in os.environ
    ):
        raise ValueError(
            "Muse S replay requires NOHA_MUSE=1, NOHA_TESTNET=0 and the offline UNIVERSE source alone."
        )
    return True


def _check_profile() -> None:
    """Pin source, model and split without opening another dataset or running a study."""
    try:
        data = MANIFEST.read_bytes()
        if MANIFEST.is_symlink() or sha256(data).hexdigest() != MANIFEST_SHA256:
            raise ValueError
        spec = json.loads(data)
        if (
            spec["sealed_cutoff"] != muse_v6.CUTOFF
            or spec["minimum_clean_epochs"] != muse_v6.MIN_CLEAN
        ):
            raise ValueError
        pins = {**spec["sha256"], "services/neuro/noha/muse_v6_guard.py": GUARD_SHA256}
        for name, digest in pins.items():
            path = ROOT / name
            if path.is_symlink() or sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError
    except (OSError, ValueError):
        raise ValueError("Restore the pinned UNIVERSE model and recording reader.") from None


def verify_cache() -> None:
    """Check all pinned ranges before enabling the replay. Never fetch missing prefixes."""
    _check_profile()
    try:
        for person, (i, lab, wild) in zip(PEOPLE, _sources(), strict=True):
            if i != person:
                raise ValueError("Unexpected UNIVERSE roster")
            _local(lab)
            _local(wild)
    except (ValueError, OSError, KeyError, TypeError):
        raise ValueError("Check the local UNIVERSE Lab1 and Wild caches.") from None
    if os.getenv("NOHA_MUSE_V7") == "1":
        try:
            for pin in universe.manifest():
                if "Lab2" in pin.file or int(pin.person[3:]) not in PEOPLE:
                    universe._local(pin)  # pyright: ignore[reportPrivateUsage]
        except (ValueError, OSError, KeyError, TypeError):
            raise ValueError(
                "Check the local UNIVERSE reference and Lab 2 recordings."
            ) from None


def _validate(person: int, visit: int) -> None:
    if (
        type(person) is not int
        or person not in PEOPLE
        or type(visit) is not int
        or visit not in (1, 2)
    ):
        raise ValueError("Unknown UNIVERSE participant or visit")


def load(person: int, visit: int) -> Pair:
    """Split native clean epochs chronologically at their midpoint, preserving whole epochs."""
    from ml.eval.wearable_dates import Recording
    from ml.eval.wearable_dates import _capture as split  # pyright: ignore[reportPrivateUsage]

    _validate(person, visit)
    pins = {i: (lab, wild) for i, lab, wild in _sources()}
    first, later = pins[person]
    pin = first if visit == 1 else later
    capture = _capture(_local(pin), extended=True)
    if visit == 2:
        stamp = next(_rows(_local(first)), None)
        if stamp is None or stamp[0].date() >= capture.start.date():
            raise ValueError("Expected a Wild recording on a later date than Lab1")
    record = Recording(str(person), capture.start, pin.file, muse.HZ)
    pair = split([record], lambda _: capture.readings(True), set())
    for epochs in pair:
        epochs.setflags(write=False)
    return pair


class Field:
    """Keep the Lab1 roster and at most one return visit per engine, all in memory."""

    def __init__(self) -> None:
        verify_cache()
        # A preview for one participant can proceed while another Lab1 file is decoded.
        self._first_locks = {person: Lock() for person in PEOPLE}
        self._return_lock = Lock()
        self._fit_lock = Lock()
        self._first: dict[int, Pair] = {}
        self._latest: tuple[int, Pair] | None = None
        self._model: Encoder | None = None

    def read(self, person: int, visit: int) -> Pair:
        _validate(person, visit)
        if visit == 1:
            with self._first_locks[person]:
                if person not in self._first:
                    self._first[person] = load(person, 1)
                return self._first[person]
        with self._return_lock:
            if self._latest is None or self._latest[0] != person:
                self._latest = person, load(person, 2)
            return self._latest[1]

    def model(self) -> Encoder:
        with self._fit_lock:
            if self._model is None:
                pairs = [self.read(i, 1) for i in PEOPLE]
                eligible = [pair for pair in pairs if min(map(len, pair)) >= MIN_CLEAN]
                self._model = muse_v6.OneDayMuse.fit(eligible)
            return self._model
