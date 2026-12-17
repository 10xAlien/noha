"""Local public Muse replay. The visit selector never enters the biometric encoder."""

from typing import TYPE_CHECKING, cast
from zipfile import BadZipFile

import numpy as np
from scipy.signal import resample_poly  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

from data import heroic, muse

from . import protocol as p
from .encoder import Matrix
from .muse import CUTOFF, MIN_CLEAN
from .muse_guard import public_model
from .recordings import Recordings, RecordingsError, verify_signature
from .vault.drift import DayProfile
from .vault.gate import Credential, UnlockError
from .vault.signing import Signature

if TYPE_CHECKING:
    from .replay import Summary

_ARCHIVE_ERRORS = (BadZipFile, OSError, ValueError, KeyError, IndexError)
_ARCHIVE_MESSAGE = "Check the HEROIC Muse 2 archive and the selected recording."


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
        self._counts: dict[int, int] = {}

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
            required=MIN_CLEAN,
            total=len(a),
        )

    def _enrollment(self, person: int) -> tuple[Matrix, Matrix]:
        try:
            reads = muse.load(person, 2)
            sessions = public_model().enroll(reads)
            return sessions, np.concatenate(reads)
        except (*_ARCHIVE_ERRORS, np.linalg.LinAlgError):
            raise RecordingsError(_ARCHIVE_MESSAGE) from None

    def enroll(self, person: int, device: bytes) -> Credential:
        self.summaries = []
        sessions, epochs = self._enrollment(person)
        try:
            result = Credential.enroll(sessions, device, profile=DayProfile(CUTOFF))
        except ValueError:
            raise RecordingsError("Choose a recording with more stable EEG.") from None
        self.summaries = _summaries(epochs)
        return result

    def _probe(
        self, credential: Credential, device: bytes, person: int, minute: int
    ) -> tuple[Matrix, Matrix]:
        self.summaries = []
        if credential.day_profile(device).cutoff != CUTOFF:
            raise UnlockError
        if type(minute) is not int or minute not in self.available(person):
            raise RecordingsError("Choose an available return recording.")
        offset, slot = divmod(minute - 1, 2)
        try:
            epochs = muse.load(person, 4 + offset)[slot]
            model = public_model()
        except _ARCHIVE_ERRORS:
            raise RecordingsError(_ARCHIVE_MESSAGE) from None
        try:
            return model.probe(epochs), epochs
        except (ValueError, np.linalg.LinAlgError):
            raise UnlockError from None

    def sign(
        self, credential: Credential, device: bytes, person: int, minute: int, digest: bytes
    ) -> Signature:
        sample, epochs = self._probe(credential, device, person, minute)
        signed = credential.sign(sample, device, digest)
        verify_signature(credential, signed, digest)
        self.summaries = _summaries(epochs)
        return signed

    def reissue(
        self, credential: Credential, device: bytes, person: int, minute: int, new_device: bytes
    ) -> Credential:
        sample, epochs = self._probe(credential, device, person, minute)
        sessions, _ = self._enrollment(person)
        try:
            rebound = credential.reissue(sample, device, sessions, new_device)
        except ValueError:
            raise RecordingsError("Could not reissue this Muse credential.") from None
        if rebound.commitment != credential.commitment:
            raise UnlockError
        self.summaries = _summaries(epochs)
        return rebound
