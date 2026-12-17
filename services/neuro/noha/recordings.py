"""Replay named EEG visits through the local BCH and ML-DSA gate."""

import json
import os
import stat
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from functools import cache
from hashlib import sha256
from http.client import HTTPException
from itertools import batched, combinations, product
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import numpy as np
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from pydantic import BaseModel, ConfigDict, Field

from data import visits
from ml.eval.sealed import DEMO_CUTOFF
from ml.eval.visits import HELD_OUT
from ml.train.phase import PhaseEncoder

from . import protocol as p
from .crossday import EPOCHS, MIN_CLEAN, channel_checks, reading
from .encoder import SAMPLE_RATE, WINDOW, Matrix
from .extended import ExtendedEncoder, quality
from .joint import JointEncoder, View
from .longitudinal import DIMENSIONS, SPATIAL, Projection
from .margin import MarginEncoder
from .mixed import CUTOFF as MIXED_CUTOFF
from .mixed import MixedEncoder
from .vault.drift import DayProfile
from .vault.gate import Credential, UnlockError
from .vault.signing import CONTEXT, Signature
from .weighted import CUTOFF as WEIGHTED_CUTOFF
from .weighted import WeightedEncoder

if TYPE_CHECKING:
    from .replay import Summary


MODEL = Path(__file__).resolve().parents[3] / "ml" / "models" / "joint-v1.json"
MODEL_HASH = "3c1f76177d658b8486d60daf29281bd0d84230f08d23588ff60b8d8395b67325"
MIXED_MODEL = MODEL.with_name("mixed-v1.json")
MIXED_HASH = "53dbd1b89a81c665ea310f3d8e52e9c4ce1253ee6dd0398b49867f1c01b72ec3"
# Separate short protocol calibrated on Dortmund development participants.
EXTERNAL_CUTOFF = 1.35
type ReplayEncoder = WeightedEncoder | MarginEncoder | JointEncoder | MixedEncoder
_DAY_SHAPE = (2, 2, 4, 60 * SAMPLE_RATE)
_DAY_BYTES = 2 * 2 * 4 * 60 * SAMPLE_RATE * 4


class RecordingsError(Exception):
    """Safe guidance for the console. Never expose a path, sample or match statistic."""


def _weights(path: Path, expected: str) -> dict[str, object]:
    try:
        data = path.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError
        return json.loads(data)["coefficients"]
    except (OSError, ValueError, KeyError, TypeError):
        raise RecordingsError("Restore the pinned EEG models and restart the engine.") from None


def _branch(values: dict[str, object], name: str, width: int) -> Projection:
    def coefficient(field: str, shape: tuple[int, ...]) -> Matrix:
        value = np.asarray(values[f"{name}.{field}"], dtype=np.float64)
        if value.shape != shape or not np.isfinite(value).all():
            raise RecordingsError("Invalid EEG model coefficients.")
        value.setflags(write=False)
        return value

    return Projection(
        coefficient("median", (width,)),
        coefficient("scale", (width,)),
        coefficient("center", (width,)),
        coefficient("whitening", (width, width)),
    )


@cache
def load_joint(path: Path = MODEL) -> JointEncoder:
    """Cache only shared projections fitted on development recordings."""
    values = _weights(path, MODEL_HASH)

    def view(name: str) -> View:
        return View(
            _branch(values, name + ".spatial", SPATIAL),
            _branch(values, name + ".temporal", DIMENSIONS - SPATIAL),
        )

    return JointEncoder(view("paired"), view("opened"), view("closed"))


@cache
def load_mixed(path: Path = MIXED_MODEL) -> MixedEncoder:
    weights = _weights(path, MIXED_HASH)

    def pair(name: str, first: str, width: int) -> tuple[Projection, Projection]:
        return (
            _branch(weights, f"{name}.{first}", width),
            _branch(weights, f"{name}.closed", width),
        )

    return MixedEncoder(
        PhaseEncoder(load_joint(), pair("shape", "open", 240), pair("phase", "open", 144)),
        pair("coherence", "paired", 72),
        pair("lag", "paired", 72),
    )


def _model(credential: Credential, device: bytes) -> ReplayEncoder:
    # Day records authenticate their exact binary64 cutoff under the device seal.
    # Resolve one encoder before signing. A mismatch never triggers another attempt.
    cutoff = credential.day_profile(device).cutoff
    if cutoff == WEIGHTED_CUTOFF:
        return WeightedEncoder(MarginEncoder(load_mixed()))
    if cutoff == EXTERNAL_CUTOFF:
        return MarginEncoder(load_mixed())
    if cutoff == MIXED_CUTOFF:
        return load_mixed()
    if cutoff == DEMO_CUTOFF:
        return load_joint()
    raise UnlockError


class _Visit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    day: date
    sha256: str = Field(pattern="^[0-9a-f]{64}$")


class _Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    format: Literal["noha-visits-f32le-v1", "noha-visits-f32le-v2"]
    rateHz: Literal[160]
    units: Literal["V"]
    channels: tuple[str, str, str, str]
    enrollment: _Visit
    later: _Visit


def _directory(path: Path) -> int:
    """Walk the absolute path one descriptor at a time, refusing symlinks."""
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open("/", flags)
    try:
        for name in path.parts[1:]:
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError
        return fd
    except BaseException:
        os.close(fd)
        raise


def _read(fd: int, name: str, limit: int) -> bytes:
    handle = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(handle, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_nlink != 1
            or info.st_size > limit
        ):
            raise ValueError
        payload = stream.read(limit + 1)
        if len(payload) != info.st_size:
            raise ValueError
        return payload


def _day(fd: int, name: str, expected: _Visit, *, extended: bool = False) -> Matrix:
    length = _DAY_BYTES * (2 if extended else 1)
    data = _read(fd, name, length)
    if len(data) != length or sha256(data).hexdigest() != expected.sha256:
        raise ValueError
    values = np.frombuffer(data, dtype="<f4").reshape(*_DAY_SHAPE[:-1], -1)
    if not np.isfinite(values).all():
        raise ValueError
    return values.astype(np.float64)


def _distinct(days: list[Matrix]) -> None:
    """Reject duplicate minutes, repeated epochs and overlapping slice boundaries."""
    seen: set[bytes] = set()
    streams = [stream for day in days for pair in day for stream in pair]
    for stream in streams:
        for block in np.split(stream, stream.shape[-1] // WINDOW, axis=-1):
            key = block.tobytes()
            if key in seen:
                raise RecordingsError("Use distinct, non-overlapping EEG intervals.")
            seen.add(key)
    # Catch a shifted overlap, even when neither recording starts on an epoch boundary.
    for x, y in combinations(streams, 2):
        if (
            x[:, :WINDOW].T.tobytes() in y.T.tobytes()
            or y[:, :WINDOW].T.tobytes() in x.T.tobytes()
        ):
            raise RecordingsError("Use distinct, non-overlapping EEG intervals.")


def _public(person: int, sessions: tuple[int, ...], minute: int) -> Matrix:
    def signal(request: tuple[int, bool]) -> Matrix:
        session, closed = request
        if session != 2 and minute == 1:
            return visits.load(person, session, closed=closed)
        return visits.repeat(person, session, minute, closed=closed)

    # Fetch only the requested visit. Preserve the pairing even if downloads finish out of order.
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            streams = list(pool.map(signal, product(sessions, (False, True))))
        return np.stack([np.stack(pair) for pair in batched(streams, 2)])
    except (OSError, ValueError, KeyError, HTTPException):
        raise RecordingsError(
            "Could not verify the OpenNeuro recording. Check the connection and retry."
        ) from None


def _center(pair: Matrix) -> Matrix:
    """Apply the external cap protocol before checking the paired intervals."""
    epochs = pair.reshape(2, 4, -1, WINDOW)
    return (epochs - epochs.mean(axis=-1, keepdims=True)).reshape(pair.shape)


def _encode(model: ReplayEncoder, pair: Matrix, *, enrollment: bool = False) -> Matrix:
    try:
        if isinstance(model, WeightedEncoder) and enrollment:
            return model.enroll(pair)
        if isinstance(model, MarginEncoder):
            pair = _center(pair)
            # Both external formats use identical Margin probes at the sealed site cutoff.
            if enrollment and pair.shape[-1] == 2 * EPOCHS * WINDOW:
                return ExtendedEncoder(model).enroll(pair)
        return reading(model, pair)
    except (ValueError, np.linalg.LinAlgError):
        raise RecordingsError(
            "Too little usable signal. Choose a different recording or reading."
        ) from None


def _summaries(pairs: Matrix) -> list["Summary"]:
    from .replay import HOP, WINDOW, summarize

    return [
        summarize(signal[:, start : start + WINDOW])
        for pair in pairs
        for signal in pair
        for start in range(0, signal.shape[-1] - WINDOW + 1, HOP)
    ]


def verify_signature(credential: Credential, signed: Signature, digest: bytes) -> None:
    if signed.commitment != credential.commitment:
        raise UnlockError
    try:
        MLDSA44PublicKey.from_public_bytes(signed.public_key).verify(
            signed.signature, digest, CONTEXT
        )
    except (ValueError, InvalidSignature):
        raise UnlockError from None


class Recordings:
    """Serialize calls per vault. Only successful operations publish fresh summaries."""

    def __init__(self) -> None:
        directory = os.environ.get("NOHA_RECORDINGS")
        self._path = Path(directory) if directory is not None else None
        self._manifest: _Manifest | None = None
        self.summaries: list[Summary] = []

    @property
    def local(self) -> bool:
        return self._path is not None

    def _local_day(self, path: Path, *, later: bool) -> Matrix:
        try:
            fd = _directory(path)
            try:
                manifest = _Manifest.model_validate_json(_read(fd, "manifest.json", 2048))
                if (
                    manifest.channels != visits.CHANNELS
                    or manifest.later.day <= manifest.enrollment.day
                    or manifest.later.sha256 == manifest.enrollment.sha256
                    or self._manifest not in (None, manifest)
                ):
                    raise ValueError
                enrollment = _day(
                    fd,
                    "enrollment.f32",
                    manifest.enrollment,
                    extended=manifest.format == "noha-visits-f32le-v2",
                )
                days = [enrollment]
                if later:
                    days.append(_day(fd, "later.f32", manifest.later))
                _distinct(days)
                self._manifest = manifest
                return days[-1]
            finally:
                os.close(fd)
        except (OSError, ValueError):
            raise RecordingsError(
                "Check the local visit dates, signal files, checksums and private permissions."
            ) from None

    def _validate(self, person: int) -> None:
        if type(person) is not int or (person != 0 if self.local else person not in HELD_OUT):
            raise RecordingsError("Choose an available recording source.")

    def _first(self, person: int, *, extended: bool) -> Matrix:
        self._validate(person)
        if self._path is not None:
            return self._local_day(self._path, later=False)
        first = _public(person, (1, 2), 1)
        if not extended:
            return first
        return np.concatenate([first, _public(person, (1, 2), 2)], axis=-1)

    def _later(self, person: int, minute: int) -> Matrix:
        self._validate(person)
        available = range(4, 6) if self.local else range(1, 6)
        if type(minute) is not int or minute not in available:
            raise RecordingsError("Choose another return reading.")
        if self._path is not None:
            return self._local_day(self._path, later=True)[minute - 4].copy()
        return _public(person, (3,), minute)[0]

    def preview(self, person: int) -> p.EnrollmentQuality:
        """Only inspect enrollment data. Return quality counts without matching an identity."""
        pairs = self._first(person, extended=not self.local)
        if any(np.array_equal(pair[0], pair[1]) for pair in pairs):
            raise RecordingsError("Use distinct eyes-open and eyes-closed recordings.")
        if self.local:
            pairs = np.stack([_center(pair) for pair in pairs])
        extended = pairs.shape[-1] == 2 * EPOCHS * WINDOW
        check = quality if extended else channel_checks
        try:
            checks = np.stack([check(pair) for pair in pairs])
        except ValueError:
            raise RecordingsError(
                "Check both first-day recordings and eye conditions."
            ) from None
        first, second = checks.all(axis=2).sum(axis=1)
        counts = checks.sum(axis=1).min(axis=0).tolist()
        return p.EnrollmentQuality(
            mode="replay",
            perChannel=p.Channels[int].model_validate(
                dict(zip(visits.CHANNELS, counts, strict=True))
            ),
            first=int(first),
            second=int(second),
            required=2 * MIN_CLEAN if extended else MIN_CLEAN,
            total=checks.shape[1],
        )

    def enroll(self, person: int, device: bytes) -> Credential:
        self.summaries = []
        pairs = self._first(person, extended=not self.local)
        margin = MarginEncoder(load_mixed())
        model = margin if self.local else WeightedEncoder(margin)
        cutoff = EXTERNAL_CUTOFF if self.local else WEIGHTED_CUTOFF
        sessions = np.stack([_encode(model, pair, enrollment=True) for pair in pairs])
        try:
            credential = Credential.enroll(sessions, device, profile=DayProfile(cutoff))
        except ValueError:
            raise RecordingsError(
                "The two enrollment readings did not yield enough stable features."
            ) from None
        self.summaries = _summaries(pairs)
        return credential

    def sign(
        self, credential: Credential, device: bytes, person: int, minute: int, digest: bytes
    ) -> Signature:
        """The caller owns intent construction. The probe always comes from the return visit."""
        self.summaries = []
        pair = self._later(person, minute)
        model = _model(credential, device)
        signed = credential.sign(_encode(model, pair), device, digest)
        verify_signature(credential, signed, digest)
        self.summaries = _summaries(pair[None])
        return signed

    def reissue(
        self, credential: Credential, device: bytes, person: int, minute: int, new_device: bytes
    ) -> Credential:
        self.summaries = []
        probe = self._later(person, minute)
        model = _model(credential, device)
        pairs = self._first(person, extended=isinstance(model, WeightedEncoder))
        sessions = np.stack([_encode(model, pair, enrollment=True) for pair in pairs])
        try:
            updated = credential.reissue(_encode(model, probe), device, sessions, new_device)
        except ValueError:
            raise RecordingsError("Could not reissue the gate with these readings.") from None
        if updated.commitment != credential.commitment:
            raise UnlockError
        self.summaries = _summaries(probe[None])
        return updated
