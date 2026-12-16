"""Execute this module as a script to refresh the public Soroban fixtures."""

from hashlib import sha256
from pathlib import Path
from secrets import token_bytes

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA44PrivateKey,
    MLDSA44PublicKey,
    MLDSA65PrivateKey,
    MLDSA65PublicKey,
)
from noha.vault.signing import CONTEXT, sign_digest

HERE = Path(__file__).parent
WRONG_CONTEXT = b"noha:auth:v2"


def generate_fixtures() -> None:
    """Export public material only, using ephemeral keys and a synthetic digest."""
    digest = sha256(b"Noha test fixture for CAP-87").digest()
    seed = bytearray(token_bytes(32))
    other_context = MLDSA44PrivateKey.from_seed_bytes(seed).sign(digest, WRONG_CONTEXT)
    signed = sign_digest(seed, digest)
    prefix = digest + signed.public_key
    (HERE / "mldsa44.bin").write_bytes(prefix + signed.signature)
    (HERE / "mldsa44-v2.bin").write_bytes(prefix + other_context)
    key = MLDSA65PrivateKey.generate()
    (HERE / "mldsa65.bin").write_bytes(
        digest + key.public_key().public_bytes_raw() + key.sign(digest, CONTEXT)
    )


def test_host_vectors() -> None:
    raw = (HERE / "mldsa44.bin").read_bytes()
    alternate = (HERE / "mldsa44-v2.bin").read_bytes()
    large = (HERE / "mldsa65.bin").read_bytes()
    assert len(raw) == len(alternate) == 32 + 1312 + 2420
    assert len(large) == 32 + 1952 + 3309
    assert raw[:1344] == alternate[:1344]
    assert raw[:32] == large[:32]
    pk = MLDSA44PublicKey.from_public_bytes(raw[32:1344])
    pk.verify(raw[1344:], raw[:32], CONTEXT)
    pk.verify(alternate[1344:], raw[:32], WRONG_CONTEXT)
    with pytest.raises(InvalidSignature):
        pk.verify(alternate[1344:], raw[:32], CONTEXT)
    MLDSA65PublicKey.from_public_bytes(large[32:1984]).verify(large[1984:], raw[:32], CONTEXT)


def test_seed_and_domain_binding() -> None:
    digest = token_bytes(32)
    seed = bytearray(token_bytes(32))
    public = MLDSA44PrivateKey.from_seed_bytes(seed).public_key()
    result = sign_digest(seed, digest)
    assert seed == bytes(32)
    assert result.public_key == public.public_bytes_raw()
    assert result.commitment == sha256(result.public_key).digest()
    public.verify(result.signature, digest, b"noha:auth:v1")
    for message, context in [(bytes(32), CONTEXT), (digest, b""), (digest, WRONG_CONTEXT)]:
        with pytest.raises(InvalidSignature):
            public.verify(result.signature, message, context)


@pytest.mark.parametrize(("seed_size", "digest_size"), [(31, 32), (32, 31), (32, 33)])
def test_fail_closed(seed_size: int, digest_size: int) -> None:
    seed = bytearray(token_bytes(seed_size))
    with pytest.raises(ValueError):
        sign_digest(seed, token_bytes(digest_size))
    assert seed == bytes(seed_size)


if __name__ == "__main__":
    generate_fixtures()
