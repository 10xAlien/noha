"""Synthetic tests for the research-only cutoff carried in the sealed helper."""

from dataclasses import FrozenInstanceError, replace
from math import inf, nan, nextafter, sqrt
from secrets import token_bytes
from struct import pack

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
from noha.vault import drift, gate, projection
from noha.vault.drift import _confidence, _correlations  # pyright: ignore[reportPrivateUsage]
from noha.vault.gate import Credential, UnlockError
from noha.vault.signing import CONTEXT
from numpy.typing import NDArray

type Matrix = NDArray[np.float64]


def _vectors() -> tuple[Matrix, Matrix, Matrix]:
    rng = np.random.default_rng(33)
    axis = rng.normal(size=128)
    axis /= np.linalg.norm(axis)
    direction = rng.normal(size=128)
    direction -= (axis @ direction) * axis
    direction /= np.linalg.norm(direction)
    sessions = axis + rng.normal(size=(2, 128)) * 0.05 / sqrt(128)
    return sessions, 0.8 * axis + 0.6 * direction, 0.5 * axis + sqrt(0.75) * direction


@pytest.mark.parametrize("invalid", [nan, inf, -inf, -0.1, 0, True, 46.0])
def test_bounded_cutoff(invalid: float) -> None:
    with pytest.raises(ValueError):
        drift.DayProfile(invalid)


def test_fixed_cutoff_and_helper_version() -> None:
    config = drift.DayProfile(1.6)
    with pytest.raises(FrozenInstanceError):
        config.cutoff = 0.5  # pyright: ignore[reportAttributeAccessIssue]
    sessions, strong, _ = _vectors()
    helper = drift.mask(sessions, np.zeros(508, np.uint8), profile=config)
    assert len(helper) == drift.DAY_HELPER_SIZE == 4095
    assert drift.day_profile(helper) == config
    with pytest.raises(ValueError):
        _confidence(helper, strong)
    for invalid in (
        helper[8:],
        b"NHD1" + helper[4:],
        helper[:4] + pack(">d", nan) + helper[12:],
        helper[:4] + pack(">d", 0) + helper[12:],
    ):
        with pytest.raises(ValueError):
            drift.unmask(invalid, strong)


def test_zero_word_preserves_calibration_and_exact_cutoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessions, strong, weak = _vectors()
    # Hold the projection seed fixed. Only the masked word differs.
    monkeypatch.setattr(drift, "token_bytes", bytes)
    word = np.random.default_rng(18).integers(0, 2, 508, dtype=np.uint8)
    zero = drift.mask(sessions, np.zeros(508, np.uint8))
    masked = drift.mask(sessions, word)
    for probe in (strong, weak):
        values = _correlations(zero, probe)
        assert values.shape == (127, 16)
        assert np.array_equal(np.sort(values), np.sort(_correlations(masked, probe)))
        expected = float(values.max(axis=1).sum()) * sqrt(len(probe)) / drift.PLANES
        assert _confidence(zero, probe) == _confidence(masked, probe) == expected
    score = _confidence(zero, strong)
    equal = drift.mask(sessions, word, profile=drift.DayProfile(score))
    assert np.array_equal(drift.unmask(equal, strong), word)
    higher = drift.mask(sessions, word, profile=drift.DayProfile(nextafter(score, inf)))
    with pytest.raises(ValueError):
        drift.unmask(higher, strong)


@pytest.mark.slow
def test_impossible_cutoff_precedes_bch_unwrap_and_sign(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessions, strong, _ = _vectors()
    device = token_bytes(32)
    # Valid for the global width limit, impossible at width 128.
    credential = Credential.enroll(sessions, device, profile=drift.DayProfile(20.0))

    def unexpected(*_: object) -> None:
        pytest.fail("A failed cutoff reached the decoder, seed unwrap or signer")

    monkeypatch.setattr(projection, "_code", unexpected)
    monkeypatch.setattr(gate, "_derive", unexpected)
    monkeypatch.setattr(gate, "sign_digest", unexpected)
    with pytest.raises(UnlockError) as error:
        credential.sign(strong, device, token_bytes(32))
    assert not str(error.value)
    with pytest.raises(UnlockError):
        credential.reissue(strong, device, sessions, token_bytes(32))


@pytest.mark.slow
def test_authenticated_cutoff_binding(monkeypatch: pytest.MonkeyPatch) -> None:
    sessions, strong, _ = _vectors()
    device = token_bytes(32)
    seal = gate._seal  # pyright: ignore[reportPrivateUsage]

    def inconsistent_record(key: bytes, data: bytes | bytearray, aad: bytes) -> bytes:
        # Simulate an outer record containing a cutoff different from the wrap's salt.
        if len(data) == drift.DAY_HELPER_SIZE + 60:
            data = data[:4] + pack(">d", 1.0) + data[12:]
        return seal(key, data, aad)

    monkeypatch.setattr(gate, "_seal", inconsistent_record)
    credential = Credential.enroll(sessions, device, profile=drift.DayProfile(1.6))
    with pytest.raises(UnlockError):
        credential.sign(strong, device, token_bytes(32))


@pytest.mark.slow
def test_threshold_survives_restore_and_reissue(monkeypatch: pytest.MonkeyPatch) -> None:
    sessions, strong, weak = _vectors()
    # A low-strength probe can reconstruct this codeword without the new cutoff.
    monkeypatch.setattr(drift, "token_bytes", bytes)
    key = token_bytes(32)
    original = Credential.enroll(sessions, key, profile="drift-v1")
    assert original.sign(weak, key, token_bytes(32)).commitment == original.commitment
    enrolled = Credential.enroll(sessions, key, profile=drift.DayProfile(1.6))
    altered = bytearray(enrolled.sealed)
    altered[19] ^= 1
    for invalid in (bytes(altered), enrolled.sealed[:-8]):
        with pytest.raises(UnlockError):
            replace(enrolled, sealed=invalid).sign(strong, key, token_bytes(32))
    kem = MLKEM768PrivateKey.generate()
    backup = enrolled.backup(key, kem.public_key())
    secondary, new = token_bytes(32), token_bytes(32)
    with pytest.raises(UnlockError):
        Credential.restore(backup[:-1], kem, enrolled.commitment, secondary)
    restored = Credential.restore(backup, kem, enrolled.commitment, secondary)
    monkeypatch.setattr(drift, "token_bytes", np.random.default_rng(9).bytes)
    rotated = restored.reissue(strong, secondary, sessions, new)
    del sessions
    for credential, device in ((enrolled, key), (restored, secondary), (rotated, new)):
        assert len(credential.sealed) == 4183
        with pytest.raises(UnlockError):
            credential.sign(weak, device, token_bytes(32))
        digest = token_bytes(32)
        proof = credential.sign(strong, device, digest)
        assert proof.commitment == enrolled.commitment
        MLDSA44PublicKey.from_public_bytes(proof.public_key).verify(
            proof.signature, digest, CONTEXT
        )
