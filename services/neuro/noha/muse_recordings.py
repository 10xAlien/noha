"""Local public Muse replay. The visit selector never enters the biometric encoder."""

import os
from collections.abc import Callable
from threading import Lock, Thread
from typing import TYPE_CHECKING, NamedTuple, cast
from zipfile import BadZipFile

import numpy as np
from scipy.signal import resample_poly  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

from data import heroic, muse, muse_capture, muse_single

from . import muse_v4, muse_v4_1, muse_v4_2
from . import protocol as p
from .encoder import Matrix
from .muse import CUTOFF as V2_CUTOFF
from .muse import MIN_CLEAN
from .muse_consensus import CUTOFF as V3_CUTOFF
from .muse_consensus import ConsensusMuse
from .muse_consensus import public_model as consensus_model
from .muse_guard import GuardedMuse
from .muse_guard import public_model as guarded_model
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
_fit_lock = Lock()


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
        | muse_v4_2.OneDayMuse,
    ]
    name: str


def _profile(cutoff: float) -> _Profile:
    """Select one acquisition and encoder pair from the exact sealed cutoff."""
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


class MuseRecordings(Recordings):
    muse = True

    def __init__(self) -> None:
        super().__init__()
        if self.local:
            raise ValueError("Use a separate instance for personal recordings.")
        single = os.getenv("NOHA_MUSE_V4", "0")
        if single not in ("0", "1"):
            raise ValueError("Set NOHA_MUSE_V4 to 0 or 1.")
        self._new_cutoff = muse_v4_2.CUTOFF if single == "1" else CUTOFF
        self._counts: dict[int, int] = {}

    def prepare_calibration(self) -> None:
        """Use the setup screens to prepare public Visit 2 features in memory."""
        if self._new_cutoff != muse_v4_2.CUTOFF:
            return

        def prepare() -> None:
            try:
                _single_date_model()
            except (*_ARCHIVE_ERRORS, np.linalg.LinAlgError):
                # Enrollment will retry and report the regular recording error.
                return

        Thread(target=prepare, name="muse-calibration", daemon=True).start()

    def profile_name(self, credential: Credential | None, device: bytes) -> str:
        cutoff = (
            self._new_cutoff if credential is None else credential.day_profile(device).cutoff
        )
        return _profile(cutoff).name

    def available(self, person: int) -> list[int]:
        if type(person) is not int:
            raise RecordingsError(_ARCHIVE_MESSAGE)
        try:
            if person not in self._counts:
                self._counts[person] = len(heroic.days(person))
            count = self._counts[person]
        except _ARCHIVE_ERRORS:
            raise RecordingsError(_ARCHIVE_MESSAGE) from None
        if count not in (4, 5):
            raise RecordingsError(_ARCHIVE_MESSAGE)
        return [1, 2, 3, 4] if count == 5 else [1, 2]

    def preview_signal(self, person: int) -> list["Summary"]:
        """Use only the chosen public enrollment visit for the initial chart."""
        try:
            a, _ = muse.load(person, 2)
            return _summaries(a)
        except _ARCHIVE_ERRORS:
            raise RecordingsError(_ARCHIVE_MESSAGE) from None

    def preview(self, person: int) -> p.EnrollmentQuality:
        try:
            (_, a), (_, b) = muse.candidates(person, 2)
        except _ARCHIVE_ERRORS:
            raise RecordingsError(_ARCHIVE_MESSAGE) from None
        counts = np.minimum(a.sum(axis=0), b.sum(axis=0)).tolist()
        return p.EnrollmentQuality(
            mode="replay",
            perChannel=p.Channels[int].model_validate(
                dict(zip(muse.CHANNELS, counts, strict=True))
            ),
            first=int(a.all(axis=1).sum()),
            second=int(b.all(axis=1).sum()),
            required=muse_v4_2.MIN_CLEAN if self._new_cutoff == muse_v4_2.CUTOFF else MIN_CLEAN,
            total=len(a),
        )

    def _enrollment(self, person: int, profile: _Profile) -> tuple[Matrix, Matrix]:
        try:
            reads = profile.load(person, 2)
            sessions = profile.model().enroll(reads)
            return sessions, np.concatenate(reads)
        except (*_ARCHIVE_ERRORS, np.linalg.LinAlgError):
            raise RecordingsError(_ARCHIVE_MESSAGE) from None

    def enroll(self, person: int, device: bytes) -> Credential:
        self.summaries = []
        sessions, epochs = self._enrollment(person, _profile(self._new_cutoff))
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
        profile = _profile(credential.day_profile(device).cutoff)
        if type(minute) is not int or minute not in self.available(person):
            raise RecordingsError("Choose an available return recording.")
        offset, slot = divmod(minute - 1, 2)
        try:
            epochs = profile.load(person, 4 + offset)[slot]
            model = profile.model()
        except (*_ARCHIVE_ERRORS, np.linalg.LinAlgError):
            raise RecordingsError(_ARCHIVE_MESSAGE) from None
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
