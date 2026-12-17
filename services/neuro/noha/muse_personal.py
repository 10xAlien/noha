"""One public Lab1 enrollment, its own reference panel and separate Field probes."""

import json
from hashlib import sha256
from threading import Lock

from data import muse, universe
from ml.eval import wearable_dates

from . import muse_field, muse_v7
from .encoder import Matrix
from .vault.gate import UnlockError

# Model and panel construction are immutable for a given replay credential.
MANIFEST = muse_field.ROOT / "ml/models/muse-v7.json"
MANIFEST_HASH = "02a5ab80e4660907618a51016cae491a5f531eb2cc139fd88a78836e578e1a00"


def verify_profile() -> None:
    data = MANIFEST.read_bytes()
    if MANIFEST.is_symlink() or sha256(data).hexdigest() != MANIFEST_HASH:
        raise ValueError("Restore the pinned Muse v7 manifest.")
    plan = json.loads(data)
    if plan["cutoff"] != muse_v7.CUTOFF or plan["minimum_clean_epochs"] != muse_field.MIN_CLEAN:
        raise ValueError("Unexpected Muse v7 calibration.")
    for name, expected in plan["sha256"].items():
        path = muse_field.ROOT / name
        if path.is_symlink() or sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Restore the pinned Muse v7 reference reader and encoder.")


class PersonalField:
    """An engine has a single enrolled reference, independent of probe selection."""

    def __init__(self, source: muse_field.Field) -> None:
        verify_profile()
        self.source = source
        self._ref_lock = Lock()
        self._lab = {
            int(pin.person[3:]): pin for pin in universe.manifest() if "Lab2" in pin.file
        }
        self._latest_lab: tuple[int, muse_field.Pair] | None = None
        self.owner: int | None = None
        self.model: muse_v7.PersonalMuse | None = None

    def slots(self, person: int) -> list[int]:
        return [1, 2, 3, 4] if person in self._lab else [1, 2]

    def read(self, person: int, visit: int) -> muse_field.Pair:
        """A and B always belong to one dated visit. Visit 3 selects the lab return."""
        if visit != 3:
            return self.source.read(person, visit)
        if (
            type(person) is not int
            or person not in muse_field.PEOPLE
            or person not in self._lab
        ):
            raise ValueError("Choose a participant with a Lab 2 recording")
        if self._latest_lab and self._latest_lab[0] == person:
            return self._latest_lab[1]
        from data.universe import _capture, _local, _rows  # pyright: ignore[reportPrivateUsage]
        from ml.eval.wearable_dates import _capture as split  # pyright: ignore[reportPrivateUsage]

        pin = self._lab[person]
        first = next(
            p for p in universe.manifest() if p.person == pin.person and "Lab1" in p.file
        )
        stamp = next(_rows(_local(first)), None)
        capture = _capture(_local(pin), extended=True)
        if stamp is None or capture.start.date() <= stamp[0].date():
            raise ValueError("Lab 2 must follow enrollment on a different day")
        record = wearable_dates.Recording(pin.person, capture.start, pin.file, muse.HZ)
        pair = split([record], lambda _: capture.readings(True), set())
        for epochs in pair:
            epochs.setflags(write=False)
        self._latest_lab = person, pair
        return pair

    def bind(self, owner: int) -> None:
        if type(owner) is not int or owner not in muse_field.PEOPLE:
            raise UnlockError
        if self.owner != owner:
            self.model = None
            self.owner = owner

    def references(self, owner: int) -> list[muse_v7.Pair]:
        from .muse_reference import references

        with self._ref_lock:
            return references(owner)

    def _fit(self) -> muse_v7.PersonalMuse:

        if self.owner is None:
            raise UnlockError
        if self.model is None:
            a, b = self.source.read(self.owner, 1)
            if min(len(a), len(b)) < muse_field.MIN_CLEAN:
                raise ValueError("Insufficient enrollment signal")
            self.model = muse_v7.PersonalMuse.calibrate(
                (muse_v7.describe(a), muse_v7.describe(b)), self.references(self.owner)
            )
        return self.model

    def enroll(self, pair: muse_field.Pair) -> Matrix:
        if self.owner is None or pair is not self.source.read(self.owner, 1):
            raise UnlockError
        return self._fit().enroll()

    def probe(self, epochs: Matrix) -> Matrix:
        if len(epochs) < muse_field.MIN_CLEAN:
            raise UnlockError
        return self._fit().probe(epochs)
