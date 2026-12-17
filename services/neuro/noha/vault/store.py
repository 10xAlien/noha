"""One opt-in, offline public EEG proof credential per private local directory."""

import fcntl
import hmac
import os
import stat
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes, token_hex
from struct import Struct

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA3_256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from numpy.typing import ArrayLike

from .drift import DAY_HELPER_SIZE, DayProfile
from .gate import Credential, UnlockError
from .keystore import STATE_BYTES, KeyStore, KeyStoreError, MacKeychain
from .signing import CONTEXT

_FILE = "proof.vault"
_MAGIC = b"NOHA-L01"
_CREDENTIAL = DAY_HELPER_SIZE + 88
_BODY = Struct(f">B32s{_CREDENTIAL}s")
_SIZE = len(_MAGIC) + 12 + _BODY.size + 16
_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


class VaultError(Exception):
    """Storage, proof or authentication failed. Release no evidence about the probe."""


class Locked(VaultError):
    """Attempt budget exhausted. Only explicit deletion and new enrollment can proceed."""


def _digest(commitment: bytes, challenge: bytes) -> bytes:
    return sha256(b"noha/offline-public-eeg/v1" + commitment + challenge).digest()


@dataclass(frozen=True, slots=True, repr=False)
class LocalProof:
    """An offline self-check. No transactions or external signing requests are supported."""

    commitment: bytes
    challenge: bytes
    public_key: bytes
    signature: bytes

    def verify(self, *, expected_commitment: bytes, expected_challenge: bytes) -> None:
        if (
            len(expected_commitment) != 32
            or len(expected_challenge) != 32
            or not hmac.compare_digest(self.commitment, expected_commitment)
            or not hmac.compare_digest(self.challenge, expected_challenge)
            or not hmac.compare_digest(sha256(self.public_key).digest(), expected_commitment)
        ):
            raise VaultError
        try:
            MLDSA44PublicKey.from_public_bytes(self.public_key).verify(
                self.signature, _digest(expected_commitment, expected_challenge), CONTEXT
            )
        except (InvalidSignature, ValueError):
            raise VaultError from None


def _keys(master: bytes, slot: bytes) -> tuple[bytes, bytes]:
    material = HKDF(SHA3_256(), 64, salt=slot, info=b"noha/local-keys/v1").derive(master)
    return material[:32], material[32:]


def _state(master: bytes, slot: bytes, blob: bytes, failures: int) -> bytes:
    """Pin the immutable file and reserve attempts outside the restorable directory."""
    body = sha256(blob).digest() + bytes([failures])
    tag = hmac.digest(master, b"noha/local-state/v1" + slot + body, "sha256")
    return master + body + tag


@contextmanager
def locked_directory(path: Path, *, create: bool) -> Generator[int, None, None]:
    """Pin the physical directory and serialize all cooperating processes on its inode."""
    fd = os.open("/", _DIRECTORY)
    try:
        for index, name in enumerate(path.parts[1:], start=1):
            if create and index == len(path.parts) - 1:
                try:
                    os.mkdir(name, mode=0o700, dir_fd=fd)
                    os.fsync(fd)
                except FileExistsError:
                    pass
            child = os.open(name, _DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise VaultError
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield fd
    finally:
        os.close(fd)


def _checked(info: os.stat_result) -> None:
    if (
        not stat.S_ISREG(info.st_mode)
        or stat.S_IMODE(info.st_mode) != 0o600
        or info.st_uid != os.geteuid()
        or info.st_nlink != 1
        or info.st_size != _SIZE
    ):
        raise VaultError


def _read(directory: int) -> bytes:
    _checked(os.stat(_FILE, dir_fd=directory, follow_symlinks=False))
    fd = os.open(_FILE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        _checked(os.fstat(fd))
        blob = os.read(fd, _SIZE + 1)
        if len(blob) != _SIZE or not blob.startswith(_MAGIC):
            raise VaultError
        return blob
    finally:
        os.close(fd)


def _publish(directory: int, blob: bytes, keys: KeyStore, slot: bytes, state: bytes) -> None:
    """Link a fully synced file without replacing any existing directory entry."""
    name = ".pending-" + token_hex(16)
    fd = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory
    )
    try:
        if os.write(fd, blob) != len(blob):
            raise VaultError
        os.fsync(fd)
        _checked(os.fstat(fd))
        keys.create(slot, state)
        try:
            if not hmac.compare_digest(keys.read(slot), state):
                raise VaultError
            os.link(
                name, _FILE, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False
            )
        except (KeyStoreError, OSError, VaultError):
            keys.delete(slot)
            raise
    finally:
        os.close(fd)
        os.unlink(name, dir_fd=directory)
    os.fsync(directory)


class LocalVault:
    """A local research API. Construction is inert and the OS key store has no fallback."""

    def __init__(self, directory: Path, keys: KeyStore | None = None) -> None:
        if directory.anchor != "/" or ".." in directory.parts or len(directory.parts) < 2:
            raise VaultError("Supply a private absolute directory")
        self._path = directory
        self._slot = sha256(b"noha/local-slot/v1" + os.fsencode(directory)).digest()
        self._keys = MacKeychain() if keys is None else keys

    def enroll(
        self, sessions: ArrayLike, *, profile: DayProfile, max_failures: int = 3
    ) -> bytes:
        """Create one immutable day credential and return its public commitment to pin."""
        if (
            type(profile) is not DayProfile
            or type(max_failures) is not int
            or not 1 <= max_failures <= 255
        ):
            raise VaultError("Invalid day profile or attempt budget")
        try:
            with locked_directory(self._path, create=True) as directory:
                try:
                    os.stat(_FILE, dir_fd=directory, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    raise VaultError("Vault already exists")
                master = token_bytes(32)
                device, storage = _keys(master, self._slot)
                credential = Credential.enroll(sessions, device, profile=profile)
                if len(credential.sealed) != _CREDENTIAL or len(credential.commitment) != 32:
                    raise VaultError
                body = _BODY.pack(max_failures, credential.commitment, credential.sealed)
                nonce = token_bytes(12)
                sealed = AESGCM(storage).encrypt(nonce, body, _MAGIC + self._slot)
                blob = _MAGIC + nonce + sealed
                initial = _state(master, self._slot, blob, 0)
                _publish(directory, blob, self._keys, self._slot, initial)
                return credential.commitment
        except (OSError, ValueError, KeyStoreError):
            raise VaultError from None

    def _update(self, state: bytes) -> None:
        self._keys.update(self._slot, state)
        if not hmac.compare_digest(self._keys.read(self._slot), state):
            raise VaultError

    def prove(self, probe: ArrayLike, *, expected_commitment: bytes) -> LocalProof:
        """Consume an attempt before decoding and verify a locally generated challenge."""
        try:
            with locked_directory(self._path, create=False) as directory:
                blob = _read(directory)
                state = self._keys.read(self._slot)
                if len(state) != STATE_BYTES:
                    raise VaultError
                master, failures = state[:32], state[64]
                if not hmac.compare_digest(state, _state(master, self._slot, blob, failures)):
                    raise VaultError
                device, storage = _keys(master, self._slot)
                body = AESGCM(storage).decrypt(
                    blob[len(_MAGIC) : len(_MAGIC) + 12],
                    blob[len(_MAGIC) + 12 :],
                    _MAGIC + self._slot,
                )
                limit, commitment, sealed = _BODY.unpack(body)
                if not hmac.compare_digest(expected_commitment, commitment):
                    raise VaultError
                if failures >= limit:
                    raise Locked
                # A process crash from this point on costs an attempt.
                reserved = _state(master, self._slot, blob, failures + 1)
                self._update(reserved)
                challenge = token_bytes(32)
                signature = Credential(commitment, sealed).sign(
                    probe, device, _digest(commitment, challenge)
                )
                proof = LocalProof(
                    commitment, challenge, signature.public_key, signature.signature
                )
                proof.verify(
                    expected_commitment=expected_commitment, expected_challenge=challenge
                )
                if not hmac.compare_digest(_read(directory), blob) or not hmac.compare_digest(
                    self._keys.read(self._slot), reserved
                ):
                    raise VaultError
                self._update(_state(master, self._slot, blob, 0))
                return proof
        except (OSError, ValueError, InvalidTag, KeyStoreError, UnlockError):
            raise VaultError from None

    def delete(self) -> None:
        """Remove the separate key first. Leave the parent directory and other files alone."""
        try:
            with locked_directory(self._path, create=False) as directory:
                try:
                    _read(directory)
                except FileNotFoundError:
                    self._keys.delete(self._slot)
                    return
                self._keys.delete(self._slot)
                os.unlink(_FILE, dir_fd=directory)
                os.fsync(directory)
        except (OSError, KeyStoreError):
            raise VaultError from None
