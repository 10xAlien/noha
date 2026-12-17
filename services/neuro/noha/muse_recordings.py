"""Local public Muse replay. The visit selector never enters the biometric encoder."""

import os
from collections.abc import Callable
from threading import Lock, Thread
from typing import TYPE_CHECKING, NamedTuple, cast
from zipfile import BadZipFile, ZipFile

import numpy as np
from scipy.signal import resample_poly  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

from data import heroic, muse, muse_capture, muse_single
from data.heroic import _select, _source  # pyright: ignore[reportPrivateUsage]
from data.muse import _split, _usable  # pyright: ignore[reportPrivateUsage]

from . import muse_field, muse_v4, muse_v4_1, muse_v4_2, muse_v5, muse_v7
from . import protocol as p
from .encoder import Matrix
from .muse import CUTOFF as V2_CUTOFF
from .muse import MIN_CLEAN
from .muse_consensus import CUTOFF as V3_CUTOFF
from .muse_consensus import ConsensusMuse
from .muse_consensus import public_model as consensus_model
from .muse_guard import GuardedMuse
from .muse_guard import public_model as guarded_model
from .muse_personal import PersonalField
from .muse_v3_1 import CUTOFF, QuorumMuse, public_model
from .recordings import Recordings, RecordingsError, verify_signature
from .vault.drift import DayProfile
from .vault.gate import Credential, UnlockError
from .vault.signing import Signature

if TYPE_CHECKING:
    from .replay import Summary

_ARCHIVE_ERRORS = (BadZipFile, OSError, ValueError, KeyError, IndexError)
_ARCHIVE_MESSAGE = "Check the HEROIC Muse 2 archive and the selected recording."
V3_1_CUTOFF = CUTOFF
_SINGLE_DATE = (muse_v4_2.CUTOFF, muse_v5.CUTOFF, muse_field.CUTOFF, muse_v7.CUTOFF)
_fit_lock = Lock()
type _Pair = tuple[Matrix, Matrix]


def _single_date_model() -> muse_v4_2.OneDayMuse:
    # The shared cache can otherwise start two fits on concurrent cold requests.
    with _fit_lock:
        return muse_v4_2.public_model()


class _Profile(NamedTuple):
    load: Callable[[int, int], tuple[Matrix, Matrix]]
    model: Callable[
        [],
        ConsensusMuse
        | GuardedMuse
        | QuorumMuse
        | muse_v4.OneDayMuse
        | muse_v4_1.OneDayMuse
        | muse_v4_2.OneDayMuse
        | muse_v5.OneDayMuse
        | muse_field.Encoder
        | PersonalField,
    ]
    name: str
    enrollment_visit: int = 2
    first_return: int = 4


def _profile(cutoff: float) -> _Profile:
    """Resolve earlier profiles that have a standalone public model factory."""
    if cutoff == muse_v4_2.CUTOFF:
        return _Profile(muse_single.load, _single_date_model, "v4.2")
    if cutoff == muse_v4_1.CUTOFF:
        return _Profile(muse_single.load, muse_v4_1.public_model, "v4.1")
    if cutoff == muse_v4.CUTOFF:
        return _Profile(muse_capture.load, muse_v4.public_model, "v4")
    if cutoff == V3_1_CUTOFF:
        return _Profile(muse_capture.load, public_model, "v3.1")
    if cutoff == V3_CUTOFF:
        return _Profile(muse_capture.load, consensus_model, "v3")
    if cutoff == V2_CUTOFF:
        return _Profile(muse.load, guarded_model, "v2")
    raise UnlockError


def _summaries(epochs: Matrix) -> list["Summary"]:
    from .replay import HOP, WINDOW, summarize

    # The display uses 160 Hz. Never filter or draw across gaps between native epochs.
    streams = cast(Matrix, resample_poly(epochs, 5, 8, axis=-1, padtype="reflect"))
    return [
        summarize(x[:, start : start + WINDOW])
        for x in streams
        for start in range(0, x.shape[-1] - WINDOW + 1, HOP)
    ]


def _quality(
    a: muse.Mask, b: muse.Mask, required: int, selected: _Pair | None = None
) -> p.EnrollmentQuality:
    """Count the same slots used for enrollment, including a replacement sampling grid."""
    total = max(len(a), len(b), 1)
    if selected is not None:
        # Adaptive capture keeps only epochs that passed on all four channels.
        first, second = map(len, selected)
        counts = [min(first, second)] * len(muse.CHANNELS)
    else:
        first, second = int(a.all(axis=1).sum()), int(b.all(axis=1).sum())
        counts = np.minimum(a.sum(axis=0), b.sum(axis=0)).tolist()
    return p.EnrollmentQuality(
        mode="replay",
        perChannel=p.Channels[int].model_validate(
            dict(zip(muse.CHANNELS, counts, strict=True))
        ),
        first=first,
        second=second,
        required=required,
        total=max(total, first, second),
    )


def _readonly(pair: _Pair) -> _Pair:
    for signal in pair:
        signal.setflags(write=False)
    return pair


class _Enrollment(NamedTuple):
    pair: _Pair
    quality: p.EnrollmentQuality


def _capture(archive: ZipFile, path: str) -> _Enrollment:
    """Keep original channel counts when the first grid meets the single-date floor."""
    parts = _split(archive, path)
    fixed = _usable(parts)
    minimum = muse_single.MIN_CLEAN
    adaptive = muse_single.read(archive, path) if min(map(len, fixed)) < minimum else None
    quality = _quality(parts[0][1], parts[1][1], minimum, adaptive)
    return _Enrollment(_readonly(adaptive or fixed), quality)


class MuseRecordings(Recordings):
    muse = True

    def __init__(self) -> None:
        super().__init__()
        if self.local:
            raise ValueError("Use a separate instance for personal recordings.")
        single = os.getenv("NOHA_MUSE_V4", "0")
        if single not in ("0", "1"):
            raise ValueError("Set NOHA_MUSE_V4 to 0 or 1.")
        fifth = os.getenv("NOHA_MUSE_V5", "0")
        if fifth not in ("0", "1"):
            raise ValueError("Set NOHA_MUSE_V5 to 0 or 1.")
        self._new_cutoff = muse_v4_2.CUTOFF if single == "1" else CUTOFF
        if fifth == "1":
            self._new_cutoff = muse_v5.CUTOFF
        self.field = muse_field.enabled()
        self._field = muse_field.Field() if self.field else None
        self._error = _ARCHIVE_MESSAGE
        if self.field:
            self._new_cutoff = muse_field.CUTOFF
            self._error = (
                "Check the UNIVERSE Lab1 and Wild recordings and their signal quality."
            )
        self.personal: PersonalField | None = None
        if self._field and os.getenv("NOHA_MUSE_V7") == "1":
            self.personal = PersonalField(self._field)
            self._new_cutoff = muse_v7.CUTOFF
        self._counts: dict[int, int] = {}
        # Public Visit 2 only (twelve people) and the latest public return pair.
        self._visits: dict[int, _Enrollment] = {}
        self._latest: tuple[int, int, _Pair] | None = None
        self._calibration: muse_v4_2.OneDayMuse | None = None
        self._v5: muse_v5.OneDayMuse | None = None

    def _visit(self, person: int) -> _Enrollment:
        if self._field is not None:
            pair = self._field.read(person, 1)
            # Both chronological halves contain only epochs clean on all four channels.
            empty = np.empty((0, 4), dtype=bool)
            return _Enrollment(pair, _quality(empty, empty, muse_field.MIN_CLEAN, pair))
        if type(person) is not int or person not in range(1, 13):
            raise ValueError("Unknown HEROIC participant")
        if person not in self._visits:
            with _source() as (archive, roster):
                visit = _select(_select(roster, person), 2)
                self._visits[person] = _capture(archive, visit.path)
        return self._visits[person]

    def _pairs(self) -> list[_Pair]:
        """Share one ordered set of verified Visit 2 captures across both fits."""
        if len(self._visits) != 12:
            # _source verifies the archive SHA once for the remaining captures.
            with _source() as (archive, roster):
                if len(roster) != 12:
                    raise ValueError("Unexpected HEROIC roster")
                for person, visits in enumerate(roster, 1):
                    self._counts[person] = len(visits)
                    if person not in self._visits:
                        self._visits[person] = _capture(archive, _select(visits, 2).path)
        return [self._visits[i].pair for i in range(1, 13)]

    def _fit(self) -> muse_v4_2.OneDayMuse:
        with _fit_lock:
            if self._calibration is None:
                self._calibration = muse_v4_2.OneDayMuse.fit(self._pairs())
            return self._calibration

    def _fit_v5(self) -> muse_v5.OneDayMuse:
        with _fit_lock:
            if self._v5 is None:
                self._v5 = muse_v5.OneDayMuse.fit(self._pairs())
                # v5 embeds the original v4.2 encoder. Restored v4.2 credentials
                # use only that encoder, even when new enrollments opt into v5.
                if self._calibration is None:
                    self._calibration = self._v5.spatial
            return self._v5

    def _read(self, person: int, ordinal: int) -> _Pair:
        if ordinal == 2:
            return self._visit(person).pair
        previous = self._latest
        if previous is not None and previous[:2] == (person, ordinal):
            return previous[2]
        pair = _readonly(muse_single.load(person, ordinal))
        self._latest = person, ordinal, pair
        return pair

    def _selected(self, cutoff: float) -> _Profile:
        """Use the exact authenticated cutoff for existing credentials."""
        if self._field is not None:
            if self.personal:
                if cutoff != muse_v7.CUTOFF:
                    raise UnlockError
                personal = self.personal
                return _Profile(personal.read, lambda: personal, "v7", 1, 2)
            if cutoff != muse_field.CUTOFF:
                raise UnlockError
            return _Profile(self._field.read, self._field.model, "v6", 1, 2)
        if cutoff == muse_v5.CUTOFF:
            return _Profile(self._read, self._fit_v5, "v5")
        profile = _profile(cutoff)
        if cutoff == muse_v4_2.CUTOFF and self._visits:
            return _Profile(self._read, self._fit, profile.name)
        return profile

    def prepare_calibration(self) -> None:
        """Use the setup screens to prepare enrollment features in memory."""
        if not self.personal and self._new_cutoff not in _SINGLE_DATE:
            return

        def prepare() -> None:
            try:
                if self.personal:
                    # Warm the public panel only. Enrollment binds its own exclusion.
                    self.personal.references(muse_field.DEFAULT)
                else:
                    self._selected(self._new_cutoff).model()
            except (*_ARCHIVE_ERRORS, np.linalg.LinAlgError):
                # Enrollment will retry and report the regular recording error.
                return

        Thread(target=prepare, name="muse-calibration", daemon=True).start()

    def profile_name(self, credential: Credential | None, device: bytes) -> str:
        cutoff = (
            self._new_cutoff if credential is None else credential.day_profile(device).cutoff
        )
        return self._selected(cutoff).name

    def available(self, person: int) -> list[int]:
        if type(person) is not int:
            raise RecordingsError(self._error)
        if self.field:
            if person not in muse_field.PEOPLE:
                raise RecordingsError(self._error)
            return self.personal.slots(person) if self.personal else [1, 2]
        try:
            if person not in self._counts:
                self._counts[person] = len(heroic.days(person))
            count = self._counts[person]
        except _ARCHIVE_ERRORS:
            raise RecordingsError(self._error) from None
        if count not in (4, 5):
            raise RecordingsError(self._error)
        return [1, 2, 3, 4] if count == 5 else [1, 2]

    def preview_signal(self, person: int) -> list["Summary"]:
        """Use only the chosen public enrollment visit for the initial chart."""
        try:
            if self._new_cutoff in _SINGLE_DATE:
                pair = self._visit(person).pair
            else:
                pair = muse.load(person, 2)
                if min(map(len, pair)) < MIN_CLEAN:
                    pair = muse_capture.load(person, 2)
            return _summaries(pair[0])
        except _ARCHIVE_ERRORS:
            raise RecordingsError(self._error) from None

    def preview(self, person: int) -> p.EnrollmentQuality:
        try:
            if self._new_cutoff in _SINGLE_DATE:
                return self._visit(person).quality.model_copy(deep=True)
            (_, a), (_, b) = muse.candidates(person, 2)
            fixed = _quality(a, b, MIN_CLEAN)
            if min(fixed.first, fixed.second) >= MIN_CLEAN:
                return fixed
            return _quality(a, b, MIN_CLEAN, muse_capture.load(person, 2))
        except _ARCHIVE_ERRORS:
            raise RecordingsError(self._error) from None

    def _enrollment(self, person: int, profile: _Profile) -> tuple[Matrix, Matrix]:
        try:
            reads = profile.load(person, profile.enrollment_visit)
            if self.field and min(map(len, reads)) < muse_field.MIN_CLEAN:
                raise RecordingsError(
                    "Choose a Lab1 recording with 24 clean epochs in each half."
                )
            sessions = profile.model().enroll(reads)
            return sessions, np.concatenate(reads)
        except (*_ARCHIVE_ERRORS, np.linalg.LinAlgError):
            raise RecordingsError(self._error) from None

    def enroll(self, person: int, device: bytes) -> Credential:
        self.summaries = []
        if self.personal:
            self.personal.bind(person)
        sessions, epochs = self._enrollment(person, self._selected(self._new_cutoff))
        try:
            result = Credential.enroll(sessions, device, profile=DayProfile(self._new_cutoff))
        except ValueError:
            raise RecordingsError("Choose a recording with more stable EEG.") from None
        self.summaries = _summaries(epochs)
        return result

    def _probe(
        self, credential: Credential, device: bytes, person: int, minute: int
    ) -> tuple[Matrix, Matrix, _Profile]:
        self.summaries = []
        profile = self._selected(credential.day_profile(device).cutoff)
        if type(minute) is not int or minute not in self.available(person):
            raise RecordingsError("Choose an available return recording.")
        offset, slot = divmod(minute - 1, 2)
        try:
            epochs = profile.load(person, profile.first_return + offset)[slot]
            if self.field and len(epochs) < muse_field.MIN_CLEAN:
                raise UnlockError
            model = profile.model()
        except (*_ARCHIVE_ERRORS, np.linalg.LinAlgError):
            raise RecordingsError(self._error) from None
        try:
            return model.probe(epochs), epochs, profile
        except (ValueError, np.linalg.LinAlgError):
            raise UnlockError from None

    def sign(
        self, credential: Credential, device: bytes, person: int, minute: int, digest: bytes
    ) -> Signature:
        sample, epochs, _ = self._probe(credential, device, person, minute)
        signed = credential.sign(sample, device, digest)
        verify_signature(credential, signed, digest)
        self.summaries = _summaries(epochs)
        return signed

    def reissue(
        self, credential: Credential, device: bytes, person: int, minute: int, new_device: bytes
    ) -> Credential:
        sample, epochs, profile = self._probe(credential, device, person, minute)
        sessions, _ = self._enrollment(person, profile)
        try:
            rebound = credential.reissue(sample, device, sessions, new_device)
        except ValueError:
            raise RecordingsError("Could not reissue this Muse credential.") from None
        if rebound.commitment != credential.commitment:
            raise UnlockError
        self.summaries = _summaries(epochs)
        return rebound
