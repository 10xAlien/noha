"""Offline synthetic controls for the optional simplex and BCH profile."""

from dataclasses import replace
from hashlib import sha256, shake_256
from secrets import token_bytes
from typing import cast

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
from noha.vault import drift, projection
from noha.vault.gate import Credential, UnlockError
from noha.vault.signing import CONTEXT
from numpy.typing import NDArray

type Matrix = NDArray[np.float64]


def vectors(width: int, rows: int, cosine: float) -> tuple[Matrix, Matrix, Matrix]:
    """Two distinct directions and noisy enrollment blocks, never a template probe."""
    rng = np.random.default_rng(39)
    axis = rng.normal(size=width)
    other = rng.normal(size=width)
    axis /= np.linalg.norm(axis)
    other -= (other @ axis) * axis
    other /= np.linalg.norm(other)
    enrollment = axis + 0.08 * rng.normal(size=(rows, width)) / np.sqrt(width)
    probe = cosine * axis + np.sqrt(1 - cosine**2) * other
    return enrollment, probe, other


def test_inner_code_round_trip_and_noncanonical_helpers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessions, probe, _ = vectors(64, 3, 0.99)
    monkeypatch.setattr(drift, "token_bytes", bytes)
    # Cover every 4-bit symbol in the 127 groups.
    word = np.unpackbits(np.arange(127, dtype=np.uint8)[:, None], axis=1)[:, -4:].ravel()
    helper = drift.mask(sessions, word)
    assert len(helper) == drift.HELPER_SIZE == 4087
    assert np.array_equal(drift.unmask(helper, probe), word)
    for invalid in (
        helper[:-1],
        b"BAD!" + helper[4:],
        helper[:38] + helper[40:42] + helper[40:],  # Duplicate index
        helper[:-1] + b"\x01",  # Nonzero padding
    ):
        with pytest.raises(ValueError):
            drift.unmask(invalid, probe)
    for malformed in (np.zeros(64), np.ones(65), np.full(64, np.nan), sessions):
        with pytest.raises(ValueError):
            drift.unmask(helper, malformed)


def test_no_fallback_or_unstable_enrollment() -> None:
    x = np.ones(64)
    word = np.zeros(508, dtype=np.uint8)
    for invalid in (x, [x], [x, -x], [x, x * np.nan], np.ones((2, 15)), np.ones((2, 2049))):
        with pytest.raises(ValueError):
            drift.mask(invalid, word)
    with pytest.raises(ValueError, match="Unknown projection"):
        Credential.enroll([x, x], token_bytes(32), profile=cast(projection.Profile, "unknown"))


@pytest.mark.slow
def test_original_helper_encoding_is_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(153)
    sessions = rng.normal(size=64) + 0.05 * rng.normal(size=(3, 64))
    monkeypatch.setattr(projection, "token_bytes", bytes)
    secret = bytearray(range(32))
    helper = projection.commit(sessions, secret)
    assert sha256(helper).hexdigest() == (
        "e24862707b9f121cfcdf592707d6db86d10b9c9344b9d6d7b22f474f9d0f1198"
    )
    assert helper == projection.commit(sessions, secret, profile="legacy")


@pytest.mark.slow
@pytest.mark.parametrize("rows,width", [(3, 16), (3, 1024), (2, 2048)])
def test_fresh_probe_regenerates_only_selected_planes(
    rows: int, width: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions, probe, unrelated = vectors(width, rows, 0.4)
    draws = 0

    def counted(data: bytes) -> object:
        nonlocal draws
        draws += 1
        return shake_256(data)

    monkeypatch.setattr(drift, "shake_256", counted)
    monkeypatch.setattr(drift, "token_bytes", np.random.default_rng(72).bytes)
    key, digest = token_bytes(32), token_bytes(32)
    credential = Credential.enroll(sessions, key, profile="drift-v1")
    assert draws == drift.POOL == 49_152
    signed = credential.sign(probe, key, digest)
    assert draws - drift.POOL == drift.PLANES == 1_905
    assert signed.commitment == credential.commitment
    MLDSA44PublicKey.from_public_bytes(signed.public_key).verify(
        signed.signature, digest, CONTEXT
    )
    with pytest.raises(UnlockError):
        credential.sign(unrelated, key, token_bytes(32))
    with pytest.raises(UnlockError):
        credential.sign(probe, token_bytes(32), token_bytes(32))
    with pytest.raises(UnlockError):
        replace(credential, sealed=credential.sealed[:1202]).sign(probe, key, digest)


@pytest.mark.slow
def test_full_secret_and_authenticated_unwrap(monkeypatch: pytest.MonkeyPatch) -> None:
    sessions, probe, _ = vectors(80, 2, 0.55)
    secret = bytearray(token_bytes(32))
    helper = projection.commit(sessions, secret, profile="drift-v1")
    assert projection.recover(helper, probe) == secret
    key = token_bytes(32)
    credential = Credential.enroll(sessions, key, profile="drift-v1")

    # An incorrect secret must fail at the authenticated wrap even if BCH reports success.
    def wrong_secret(*_: object) -> bytearray:
        return bytearray(32)

    monkeypatch.setattr(projection, "recover", wrong_secret)
    with pytest.raises(UnlockError):
        credential.sign(probe, key, token_bytes(32))


@pytest.mark.slow
def test_backup_and_reissue_retain_profile() -> None:
    sessions, probe, unrelated = vectors(64, 2, 0.55)
    key, second, third = token_bytes(32), token_bytes(32), token_bytes(32)
    enrolled = Credential.enroll(sessions, key, profile="drift-v1")
    kem = MLKEM768PrivateKey.generate()
    backup = enrolled.backup(key, kem.public_key())
    restored = Credential.restore(backup, kem, enrolled.commitment, second)
    with pytest.raises(UnlockError):
        restored.sign(unrelated, second, token_bytes(32))
    rotated = restored.reissue(probe, second, sessions, third)
    assert len(rotated.sealed) == len(restored.sealed) == len(enrolled.sealed) == 4175
    assert rotated.sign(probe, third, token_bytes(32)).commitment == enrolled.commitment
