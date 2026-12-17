"""Encrypted desktop replay state. The Keychain points to one immutable snapshot."""

import os
import stat
from contextlib import suppress
from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
from pathlib import Path
from secrets import token_bytes

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .keystore import STATE_BYTES, KeyStore, KeyStoreError, MacKeychain, MemoryKeyStore
from .store import VaultError, locked_directory

_PREFIX = "session-"
_SCOPE = b"noha/replay-session/v1"
_MAX_BYTES = 32 * 1024 * 1024
_NONCE = 12
_TAG = 16


class SessionStoreError(Exception):
    """The protected state could not be loaded or committed."""


class StaleArchive(SessionStoreError):
    """An import would replace newer local policy or revive a retired signer."""


@dataclass(frozen=True, slots=True, repr=False)
class Checkpoint:
    signer: bytes
    digest: bytes | None = None  # None retires a replaced signer.


class ArchiveHistory:
    """One opaque checkpoint per signer. Call under the vault or storage lock."""

    def __init__(self, keys: KeyStore | None = None, scope: bytes = b"") -> None:
        self._keys = MemoryKeyStore() if keys is None else keys
        self._scope = scope

    def record(self, checkpoint: Checkpoint, *, importing: bool = False) -> None:
        if len(checkpoint.signer) != 32 or (importing and checkpoint.digest is None):
            raise SessionStoreError
        slot = sha256(b"noha/replay-import/v1" + self._scope + checkpoint.signer).digest()
        if checkpoint.digest is None:
            state = b"\x02" + slot + bytes(64)
        else:
            if len(checkpoint.digest) != 32:
                raise SessionStoreError
            state = b"\x01" + slot + checkpoint.digest + bytes(32)
        try:
            previous = self._keys.read(slot)
        except KeyStoreError:
            # A failed read is never proof of absence. Exclusive creation must succeed.
            self._keys.create(slot, state)
        else:
            if importing:
                if not compare_digest(previous, state):
                    raise StaleArchive
                return
            self._keys.update(slot, state)
        if not compare_digest(self._keys.read(slot), state):
            raise SessionStoreError


def _name(version: bytes) -> str:
    return f"{_PREFIX}{version.hex()}.vault"


def _check(info: os.stat_result) -> None:
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o600
        or not _NONCE + _TAG <= info.st_size <= _MAX_BYTES + _NONCE + _TAG
    ):
        raise SessionStoreError


def _read(directory: int, version: bytes) -> bytes:
    name = _name(version)
    _check(os.stat(name, dir_fd=directory, follow_symlinks=False))
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=directory), "rb") as stream:
        info = os.fstat(stream.fileno())
        _check(info)
        blob = stream.read(info.st_size + 1)
    if len(blob) != info.st_size or not compare_digest(sha256(blob).digest(), version):
        raise SessionStoreError
    return blob


def _stage(directory: int, version: bytes, blob: bytes) -> None:
    """The snapshot is unreachable through the protected pointer until fully synced."""
    name = _name(version)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(name, flags, 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(blob)
            stream.flush()
            os.fsync(fd)
            _check(os.fstat(fd))
        os.fsync(directory)
        _read(directory, version)
    except (OSError, SessionStoreError):
        os.unlink(name, dir_fd=directory)
        raise


class SessionStore:
    """Only an explicit load can authorize overwriting a previously saved session."""

    def __init__(self, directory: Path, keys: KeyStore | None = None) -> None:
        if directory.anchor != "/" or ".." in directory.parts or len(directory.parts) < 2:
            raise SessionStoreError("Supply a private absolute directory.")
        self._path = directory
        self._keys = MacKeychain() if keys is None else keys
        self._slot = sha256(_SCOPE + os.fsencode(directory)).digest()
        self._history = ArchiveHistory(self._keys, self._slot)
        self._empty = b"\x00" + self._slot + bytes(64)
        self._version = b""

    def _current(self, directory: int) -> tuple[bytes, bytes | None]:
        try:
            state = self._keys.read(self._slot)
        except KeyStoreError:
            if any(name.startswith(_PREFIX) for name in os.listdir(directory)):
                raise SessionStoreError from None
            # Require protected storage before enrollment. Create never replaces a slot.
            self._keys.create(self._slot, self._empty)
            state = self._keys.read(self._slot)
            if not compare_digest(state, self._empty):
                raise SessionStoreError
        if compare_digest(state, self._empty):
            return b"", None
        if len(state) != STATE_BYTES or state[:33] != b"\x01" + self._slot:
            raise SessionStoreError
        key, version = state[33:65], state[65:]
        blob = _read(directory, version)
        data = AESGCM(key).decrypt(blob[:_NONCE], blob[_NONCE:], _SCOPE + self._slot)
        return version, data

    def load(self) -> bytes | None:
        try:
            with locked_directory(self._path, create=True) as directory:
                self._version, data = self._current(directory)
                return data
        except (OSError, ValueError, InvalidTag, KeyStoreError, VaultError):
            raise SessionStoreError from None

    def save(
        self,
        data: bytes,
        *,
        incoming: Checkpoint | None = None,
        replacing: Checkpoint | None = None,
    ) -> None:
        if type(data) is not bytes or len(data) > _MAX_BYTES:
            raise SessionStoreError
        try:
            with locked_directory(self._path, create=True) as directory:
                previous, _ = self._current(directory)
                if not compare_digest(previous, self._version):
                    raise SessionStoreError("The vault changed. Reload before saving.")
                if incoming is not None:
                    if previous or replacing is not None:
                        raise SessionStoreError
                    # An empty vault may have been populated and cleared since load.
                    # Compare inside the same directory lock as the pointer update.
                    self._history.record(incoming, importing=True)
                if replacing is not None:
                    if not previous or replacing.digest is not None:
                        raise SessionStoreError
                    self._history.record(replacing)
                key, nonce = token_bytes(32), token_bytes(_NONCE)
                blob = nonce + AESGCM(key).encrypt(nonce, data, _SCOPE + self._slot)
                version = sha256(blob).digest()
                _stage(directory, version, blob)
                # One Keychain update commits both the key and the expected file digest.
                # If its outcome is uncertain, retain both ciphertexts for the next load.
                state = b"\x01" + self._slot + key + version
                self._keys.update(self._slot, state)
                if not compare_digest(self._keys.read(self._slot), state):
                    raise SessionStoreError
                self._version = version
                if previous:
                    with suppress(OSError):
                        os.unlink(_name(previous), dir_fd=directory)
                        os.fsync(directory)
        except (OSError, ValueError, InvalidTag, KeyStoreError, VaultError):
            raise SessionStoreError from None

    def erase(self, *, checkpoint: Checkpoint | None = None) -> None:
        """Invalidate the protected key before unlinking this exact loaded snapshot."""
        try:
            with locked_directory(self._path, create=True) as directory:
                previous, _ = self._current(directory)
                if not previous or not compare_digest(previous, self._version):
                    raise SessionStoreError("The vault changed. Reload before clearing.")
                if checkpoint is not None:
                    self._history.record(checkpoint)
                self._keys.update(self._slot, self._empty)
                if not compare_digest(self._keys.read(self._slot), self._empty):
                    raise SessionStoreError
                self._version = b""
                os.unlink(_name(previous), dir_fd=directory)
                os.fsync(directory)
                # Leave an empty pointer if interrupted. It contains no decryption key.
                self._keys.delete(self._slot)
        except (OSError, ValueError, InvalidTag, KeyStoreError, VaultError):
            raise SessionStoreError from None
