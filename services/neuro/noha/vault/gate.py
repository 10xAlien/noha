"""Local signing gate. The engine owns presence, intent and rate checks."""

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
from hmac import compare_digest
from secrets import token_bytes

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PrivateKey
from cryptography.hazmat.primitives.asymmetric.mlkem import (
    MLKEM768PrivateKey,
    MLKEM768PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA3_256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from numpy.typing import ArrayLike

from . import drift, projection
from .signing import Signature, sign_digest

_DEVICE = b"noha/device/v1"
_WRAP = b"noha/wrap/v1"
_BACKUP = b"noha/backup/v1"
_NONCE = 12
_TAG = 16
_KEM = 1088
_WRAPPED = _NONCE + 32 + _TAG
_SEALED_OVERHEAD = _NONCE + _WRAPPED + _TAG
_HELPERS = (projection.HELPER_SIZE, drift.HELPER_SIZE, drift.DAY_HELPER_SIZE)


class UnlockError(Exception):
    """Do not report whether a key, projection, codeword or authentication tag failed."""


def _derive(secret: bytes | bytearray, salt: bytes, purpose: bytes) -> bytes:
    return HKDF(algorithm=SHA3_256(), length=32, salt=salt, info=purpose).derive(secret)


def _aes(key: bytes) -> AESGCM:
    if len(key) != 32:
        raise ValueError("Expected a 32-byte key")
    return AESGCM(key)


def _seal(key: bytes, payload: bytes | bytearray, aad: bytes) -> bytes:
    nonce = token_bytes(_NONCE)
    return nonce + _aes(key).encrypt(nonce, payload, aad)


def _open_record(key: bytes, sealed: bytes, aad: bytes) -> bytes:
    if len(sealed) - _SEALED_OVERHEAD not in _HELPERS:
        raise ValueError("Invalid record size")
    return _aes(key).decrypt(sealed[:_NONCE], sealed[_NONCE:], aad)


def _commitment(seed: bytearray) -> bytes:
    key = MLDSA44PrivateKey.from_seed_bytes(seed)
    return sha256(key.public_key().public_bytes_raw()).digest()


@dataclass(frozen=True, slots=True)
class Credential:
    """Persist only the commitment and ciphertext. Keep the device key separately."""

    commitment: bytes
    sealed: bytes = field(repr=False)

    @classmethod
    def enroll(
        cls, sessions: ArrayLike, device_key: bytes, *, profile: projection.Profile = "legacy"
    ) -> "Credential":
        """Generate a signing seed independently from the noisy biometric gate."""
        seed = bytearray(token_bytes(32))
        try:
            return cls._issue(sessions, device_key, seed, profile)
        finally:
            seed[:] = bytes(32)

    @classmethod
    def _issue(
        cls,
        sessions: ArrayLike,
        device_key: bytes,
        seed: bytearray,
        profile: projection.Profile,
    ) -> "Credential":
        commitment = _commitment(seed)
        secret = bytearray(token_bytes(32))
        try:
            helper = projection.commit(sessions, secret, profile=profile)
            key = _derive(secret, sha256(helper).digest(), _WRAP)
            wrapped = _seal(key, seed, _WRAP + commitment)
            return cls(commitment, _seal(device_key, helper + wrapped, _DEVICE + commitment))
        finally:
            secret[:] = bytes(32)

    def _record(self, device_key: bytes) -> bytes:
        try:
            return _open_record(device_key, self.sealed, _DEVICE + self.commitment)
        except (InvalidTag, ValueError):
            raise UnlockError from None

    def day_profile(self, device_key: bytes) -> drift.DayProfile:
        """Read the authenticated enrollment profile without reconstructing a signer."""
        try:
            return drift.day_profile(self._record(device_key)[:-_WRAPPED])
        except ValueError:
            raise UnlockError from None

    @contextmanager
    def _unlock(
        self, sample: ArrayLike, device_key: bytes
    ) -> Generator[tuple[bytearray, projection.Profile], None, None]:
        record = self._record(device_key)
        helper, wrapped = record[:-_WRAPPED], record[-_WRAPPED:]
        seed = bytearray(32)
        try:
            try:
                secret = projection.recover(helper, sample)
                try:
                    key = _derive(secret, sha256(helper).digest(), _WRAP)
                    _aes(key).decrypt_into(
                        wrapped[:_NONCE], wrapped[_NONCE:], _WRAP + self.commitment, seed
                    )
                finally:
                    secret[:] = bytes(len(secret))
                if not compare_digest(_commitment(seed), self.commitment):
                    raise UnlockError
                profile: projection.Profile = "legacy"
                if len(helper) == drift.DAY_HELPER_SIZE:
                    profile = drift.day_profile(helper)
                elif len(helper) == drift.HELPER_SIZE:
                    profile = "drift-v1"
            except (InvalidTag, ValueError):
                raise UnlockError from None
            yield seed, profile
        finally:
            seed[:] = bytes(32)

    def sign(self, sample: ArrayLike, device_key: bytes, digest: bytes) -> Signature:
        """Use a fresh reading for each approved request. Never return the seed."""
        with self._unlock(sample, device_key) as (seed, _):
            return sign_digest(seed, digest)

    def reissue(
        self, sample: ArrayLike, device_key: bytes, sessions: ArrayLike, new_device_key: bytes
    ) -> "Credential":
        """Rebind the same signer to a fresh gate after successful local unlock."""
        if compare_digest(device_key, new_device_key):
            raise ValueError("Rotate the device key when reissuing")
        with self._unlock(sample, device_key) as (seed, profile):
            return self._issue(sessions, new_device_key, seed, profile)

    def backup(self, device_key: bytes, recovery: MLKEM768PublicKey) -> bytes:
        """Preserve the inner biometric wrap when moving to a recovery envelope."""
        shared, kem = recovery.encapsulate()
        key = _derive(shared, self.commitment, _BACKUP)
        return kem + _seal(key, self._record(device_key), _BACKUP + self.commitment + kem)

    @classmethod
    def restore(
        cls,
        backup: bytes,
        recovery: MLKEM768PrivateKey,
        expected_commitment: bytes,
        new_device_key: bytes,
    ) -> "Credential":
        """Pin the account's trusted commitment and require a fresh reading to sign."""
        kem = backup[:_KEM]
        try:
            shared = recovery.decapsulate(kem)
            key = _derive(shared, expected_commitment, _BACKUP)
            record = _open_record(key, backup[_KEM:], _BACKUP + expected_commitment + kem)
            sealed = _seal(new_device_key, record, _DEVICE + expected_commitment)
        except (InvalidTag, ValueError):
            raise UnlockError from None
        return cls(expected_commitment, sealed)
