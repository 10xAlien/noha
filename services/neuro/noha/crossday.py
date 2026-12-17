"""Local, offline cross-day proof. No arbitrary signing input or persistent template."""

from dataclasses import dataclass
from enum import Enum, auto
from hashlib import sha256
from secrets import token_bytes
from typing import Protocol

import numpy as np
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from numpy.typing import NDArray

from .cap import CapEncoder
from .encoder import WINDOW, Matrix, normalize
from .matching import usable_channels
from .vault.gate import Credential, UnlockError
from .vault.signing import CONTEXT


class FourChannelEncoder(Protocol):
    def embed(self, paired: Matrix, /) -> Matrix: ...


type Model = FourChannelEncoder | CapEncoder
EPOCHS = 15
MIN_CLEAN = 10
_CAP_POSITIONS = (2, 34, 21, 52)


def channel_checks(eyes: Matrix) -> NDArray[np.bool_]:
    """A channel must pass the same interval in both eye conditions."""
    return np.stack(
        [usable_channels(a) & usable_channels(b) for a, b in np.split(eyes, EPOCHS, axis=-1)]
    )


def reading(model: Model, paired: Matrix) -> Matrix:
    """Reject bad four-second epochs in both conditions before any pooling."""
    lab = isinstance(model, CapEncoder)
    channels = 61 if lab else 4
    if (
        paired.shape != (2, channels, EPOCHS * WINDOW)
        or paired.dtype.kind != "f"
        or not np.isfinite(paired).all()
        or np.array_equal(paired[0], paired[1])
    ):
        raise ValueError("Expected distinct one-minute eyes-open and eyes-closed recordings")
    eyes = paired[:, _CAP_POSITIONS] if lab else paired
    clean = channel_checks(eyes).all(axis=1)
    if clean.sum() < MIN_CLEAN:
        raise ValueError("Too little usable signal")
    if isinstance(model, CapEncoder):
        return model.embed_clean(paired.reshape(122, EPOCHS * WINDOW), clean)
    # Longitudinal features are calculated entirely within each retained epoch.
    return model.embed(paired[..., np.repeat(clean, WINDOW)])


class Outcome(Enum):
    """Internal aggregate accounting only. No per-reading scores leave the process."""

    NO_MATCH = auto()
    SEALED = auto()
    VERIFIED = auto()


@dataclass(frozen=True, slots=True, repr=False)
class Trial:
    """A throwaway replay session with an in-memory matcher and a sealed credential."""

    credential: Credential
    _reference: Matrix
    _cutoff: float

    @classmethod
    def enroll(cls, sessions: Matrix, device: bytes, cutoff: float) -> "Trial":
        if (
            sessions.ndim != 2
            or len(sessions) != 2
            or np.array_equal(sessions[0], sessions[1])
            or not 0 < cutoff <= 1
        ):
            raise ValueError("Expected two enrollment sessions and a positive threshold")
        directions = normalize(sessions)
        reference = normalize(directions.mean(axis=0))
        credential = Credential.enroll(directions, device, profile="drift-v1")
        return cls(credential, reference, cutoff)

    def check(self, probe: Matrix, device: bytes) -> Outcome:
        """Require a match, authenticated unwrap, enrollment binding and a valid signature."""
        if probe.shape != self._reference.shape or not np.isfinite(probe).all():
            return Outcome.NO_MATCH
        if (
            not np.isclose(np.linalg.norm(probe), 1.0)
            or not float(probe @ self._reference) >= self._cutoff
        ):
            return Outcome.NO_MATCH
        # Reopen from ciphertext on each attempt. Only the fresh probe enters the decoder.
        stored = Credential(self.credential.commitment, self.credential.sealed)
        digest = sha256(b"noha/crossday/replay/v1" + token_bytes(32)).digest()
        try:
            signed = stored.sign(probe, device, digest)
        except UnlockError:
            return Outcome.SEALED
        if signed.commitment != self.credential.commitment:
            raise RuntimeError("Enrolled signer changed")
        MLDSA44PublicKey.from_public_bytes(signed.public_key).verify(
            signed.signature, digest, CONTEXT
        )
        return Outcome.VERIFIED
