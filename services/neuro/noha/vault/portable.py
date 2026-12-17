"""Authenticated offline recovery archive. The 256-bit code travels separately."""

from base64 import b64decode, b64encode
from hashlib import sha256
from secrets import token_bytes

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .gate import Credential

_CONTEXT = b"noha:portable:v1"
LIMIT = 8 * 1024 * 1024


def generation_digest(credential: Credential, device_key: bytes) -> bytes:
    """Identify an issuance across device rewraps without exposing its helper."""
    inner = credential._record(device_key)  # pyright: ignore[reportPrivateUsage]
    return sha256(b"noha/issuance/v1" + inner).digest()


def seal(data: bytes) -> tuple[str, str]:
    key = token_bytes(32)
    nonce = token_bytes(12)
    archive = b64encode(nonce + AESGCM(key).encrypt(nonce, data, _CONTEXT)).decode("ascii")
    if len(archive) > LIMIT:
        raise ValueError
    return archive, key.hex()


def open_kit(archive: str, code: str) -> bytes:
    if len(archive) > LIMIT or len(code) != 64:
        raise ValueError
    blob = b64decode(archive, validate=True)
    if len(blob) < 29 or b64encode(blob).decode("ascii") != archive:
        raise ValueError
    return AESGCM(bytes.fromhex(code)).decrypt(blob[:12], blob[12:], _CONTEXT)
