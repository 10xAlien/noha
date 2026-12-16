"""The engine's only ML-DSA-44 signing domain. Never expose as an HTTP endpoint."""

from dataclasses import dataclass
from hashlib import sha256

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PrivateKey

CONTEXT = b"noha:auth:v1"


@dataclass(frozen=True, slots=True)
class Signature:
    """Only these public bytes belong in the external signer payload."""

    public_key: bytes
    signature: bytes

    @property
    def commitment(self) -> bytes:
        """Bind the payload to the compact signer identifier stored on-chain."""
        return sha256(self.public_key).digest()


def sign_digest(seed: bytearray, digest: bytes) -> Signature:
    """Consume and clear the seed buffer, signing the raw account digest once."""
    try:
        if len(digest) != 32:
            raise ValueError("Expected a 32-byte authorization digest")
        key = MLDSA44PrivateKey.from_seed_bytes(seed)
        return Signature(key.public_key().public_bytes_raw(), key.sign(digest, CONTEXT))
    finally:
        seed[:] = bytes(len(seed))
