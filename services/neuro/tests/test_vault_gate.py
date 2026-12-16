"""Synthetic embedding tests. These do not measure human recognition rates."""

from dataclasses import replace
from secrets import token_bytes

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
from hypothesis import example, given, settings
from hypothesis import strategies as st
from noha.vault import projection
from noha.vault.gate import Credential, UnlockError
from noha.vault.signing import CONTEXT
from numpy.typing import NDArray

type Vector = NDArray[np.float64]


def embeddings(seed: int) -> tuple[Vector, Vector, Vector]:
    rng = np.random.default_rng(seed)
    template = rng.normal(size=64)
    sessions = template + 0.05 * rng.normal(size=(3, 64))
    fresh = template + 0.05 * rng.normal(size=64)
    return sessions, fresh, rng.normal(size=64)


@pytest.mark.parametrize(
    "invalid",
    [
        np.ones((1, 32)),
        np.zeros((2, 32)),
        np.full((2, 32), np.nan),
        np.ones((2, 5)),
        np.stack([np.ones(32), -np.ones(32)]),
    ],
)
def test_insufficient_enrollment(invalid: Vector) -> None:
    with pytest.raises(ValueError):
        Credential.enroll(invalid, token_bytes(32))


@pytest.mark.slow
@settings(max_examples=6, deadline=None)
@example(seed=8, errors=30)
@given(seed=st.integers(0, 65535), errors=st.integers(0, 30))
def test_bch_restores_random_gate_secret(seed: int, errors: int) -> None:
    sessions, _, _ = embeddings(seed)
    secret = bytearray(token_bytes(32))
    helper = bytearray(projection.commit(sessions, secret))
    # Offset is the final 508 bits, packed MSB-first with four zero padding bits.
    start = len(helper) - (projection.WORD + 7) // 8
    for pos in np.random.default_rng(seed).choice(projection.WORD, errors, replace=False):
        helper[start + int(pos) // 8] ^= 128 >> (int(pos) % 8)
    assert projection.recover(bytes(helper), sessions[0]) == secret


@pytest.mark.slow
@settings(max_examples=5, deadline=None)
@given(seed=st.integers(0, 65535))
def test_fresh_reading_and_negative_control(seed: int) -> None:
    sessions, fresh, unrelated = embeddings(seed)
    device = token_bytes(32)
    digest = token_bytes(32)
    credential = Credential.enroll(sessions, device)
    result = credential.sign(fresh, device, digest)
    assert result.commitment == credential.commitment
    public = MLDSA44PublicKey.from_public_bytes(result.public_key)
    public.verify(result.signature, digest, CONTEXT)
    with pytest.raises(UnlockError):
        credential.sign(unrelated, device, digest)


def mutate(data: bytes, index: int) -> bytes:
    altered = bytearray(data)
    altered[index] ^= 1
    return bytes(altered)


@pytest.mark.slow
def test_gate_reissue_and_tamper_rejection() -> None:
    sessions, fresh, unrelated = embeddings(42)
    device, new_device, digest = token_bytes(32), token_bytes(32), token_bytes(32)
    old = Credential.enroll(sessions, device)
    for damaged in [
        replace(old, sealed=mutate(old.sealed, -1)),
        replace(old, commitment=mutate(old.commitment, 0)),
        replace(old, sealed=b""),
    ]:
        with pytest.raises(UnlockError):
            damaged.sign(fresh, device, digest)
    with pytest.raises(UnlockError):
        old.reissue(unrelated, device, sessions, new_device)
    with pytest.raises(ValueError):
        old.reissue(fresh, device, sessions, device)
    new = old.reissue(fresh, device, sessions, new_device)
    assert new.sealed != old.sealed
    assert new.sign(fresh, new_device, digest).commitment == old.commitment
    with pytest.raises(UnlockError):
        old.sign(fresh, new_device, digest)
    with pytest.raises(UnlockError):
        new.sign(fresh, device, digest)


@pytest.mark.slow
def test_recovery_envelope_preserves_the_gate() -> None:
    sessions, fresh, unrelated = embeddings(9)
    device, replacement, digest = token_bytes(32), token_bytes(32), token_bytes(32)
    original = Credential.enroll(sessions, device)
    recovery = MLKEM768PrivateKey.generate()
    backup = original.backup(device, recovery.public_key())
    assert backup != original.backup(device, recovery.public_key())
    expected = original.commitment
    for corrupt in [mutate(backup, 0), mutate(backup, -1), backup[:50]]:
        with pytest.raises(UnlockError):
            Credential.restore(corrupt, recovery, expected, replacement)
    with pytest.raises(UnlockError):
        Credential.restore(backup, MLKEM768PrivateKey.generate(), expected, replacement)
    with pytest.raises(UnlockError):
        Credential.restore(backup, recovery, bytes(32), replacement)
    restored = Credential.restore(backup, recovery, expected, replacement)
    with pytest.raises(UnlockError):
        restored.sign(unrelated, replacement, digest)
    assert restored.sign(fresh, replacement, digest).commitment == expected


@pytest.mark.slow
def test_projection_rotation_changes_selected_bits(monkeypatch: pytest.MonkeyPatch) -> None:
    """A deterministic sanity check on synthetic data, not a population linkage test."""
    sessions, _, _ = embeddings(13)
    # Fix projection seeds solely in this test to avoid probabilistic CI failures.
    rng = np.random.default_rng(97)
    monkeypatch.setattr(projection, "token_bytes", rng.bytes)
    secret = bytearray(token_bytes(32))
    first = projection.commit(sessions, secret)
    second = projection.commit(sessions, secret)
    # Holding the BCH message fixed cancels the codeword when XORing the offsets.
    offset_size = (projection.WORD + 7) // 8
    bits_changed = sum(
        (a ^ b).bit_count()
        for a, b in zip(first[-offset_size:], second[-offset_size:], strict=True)
    )
    assert 0.4 < bits_changed / projection.WORD < 0.6
