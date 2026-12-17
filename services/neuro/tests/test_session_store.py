"""Crash, rollback and conflict checks using private temp directories and fake keys."""

import os
import stat
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import cast

import pytest
from noha.vault import keystore
from noha.vault.keystore import KeyStoreError, MemoryKeyStore
from noha.vault.session_store import SessionStore, SessionStoreError


@pytest.fixture(autouse=True)
def no_native_keychain(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden() -> None:
        pytest.fail("Unexpected system Keychain access")

    monkeypatch.setattr(keystore, "_native", forbidden)


@pytest.fixture
def directory(tmp_path: Path) -> Path:
    return tmp_path.resolve() / "desktop"


class Device(MemoryKeyStore):
    slot = b""
    fault: str | None = None

    def create(self, slot: bytes, state: bytes) -> None:
        if self.fault == "unavailable":
            raise KeyStoreError
        super().create(slot, state)
        self.slot = slot

    def update(self, slot: bytes, state: bytes) -> None:
        if self.fault == "before":
            raise KeyStoreError
        if self.fault == "drop":
            return
        super().update(slot, state)
        if self.fault == "after":
            raise KeyStoreError


def test_inert_constructor_and_no_plaintext_fallback(directory: Path) -> None:
    SessionStore(directory)
    assert not directory.exists()
    device = Device()
    device.fault = "unavailable"
    vault = SessionStore(directory, device)
    with pytest.raises(SessionStoreError):
        vault.load()
    with pytest.raises(SessionStoreError):
        vault.save(b"private")
    assert not list(directory.iterdir())


def test_round_trip_and_rotation(directory: Path) -> None:
    device = Device()
    vault = SessionStore(directory, device)
    assert vault.load() is None
    data = b"disposable-device-material" * 1300
    vault.save(data)
    (file,) = directory.iterdir()
    initial = file.read_bytes()
    key_state = device.read(device.slot)
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    assert data[:26] not in initial and key_state[33:65] not in initial
    restarted = SessionStore(directory, device)
    assert restarted.load() == data
    restarted.save(data)
    (new,) = directory.iterdir()
    assert new != file and new.read_bytes() != initial
    assert key_state[33:65] != device.read(device.slot)[33:65]
    restarted.save(b"")
    assert SessionStore(directory, device).load() == b""


def test_path_and_payload_validation(directory: Path) -> None:
    device = Device()
    for path in (Path("relative"), Path("/"), directory / ".." / "other"):
        with pytest.raises(SessionStoreError):
            SessionStore(path, device)
    with pytest.raises(SessionStoreError):
        SessionStore(directory, device).save(cast(bytes, "invalid"))
    assert not directory.exists()
    directory.mkdir(mode=0o700)
    alias = directory.parent / "alias"
    alias.symlink_to(directory, target_is_directory=True)
    for path in (alias, alias / "nested"):
        with pytest.raises(SessionStoreError):
            SessionStore(path, device).load()
    directory.chmod(0o750)
    with pytest.raises(SessionStoreError):
        SessionStore(directory, device).save(b"no write")
    assert not list(directory.iterdir())


@pytest.mark.parametrize("damage", ["symlink", "hardlink", "pipe", "mode", "missing", "edit"])
def test_file_damage_blocks_read_and_write(directory: Path, damage: str) -> None:
    store = SessionStore(directory, MemoryKeyStore())
    store.save(b"good")
    (target,) = directory.iterdir()
    copy = directory.parent / "original"
    target.rename(copy)
    if damage == "symlink":
        target.symlink_to(copy)
    elif damage == "hardlink":
        target.hardlink_to(copy)
    elif damage == "pipe":
        os.mkfifo(target)
    elif damage == "mode":
        target.write_bytes(copy.read_bytes())
        target.chmod(0o640)
    elif damage == "edit":
        raw = copy.read_bytes()
        target.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        target.chmod(0o600)
    with pytest.raises(SessionStoreError):
        store.load()
    with pytest.raises(SessionStoreError):
        store.save(b"overwrite")
    if damage != "missing":
        target.unlink()
    copy.rename(target)
    assert store.load() == b"good"


def test_wrong_device_and_wrong_key(directory: Path) -> None:
    device = Device()
    SessionStore(directory, device).save(b"local")
    wrong = SessionStore(directory, MemoryKeyStore())
    with pytest.raises(SessionStoreError):
        wrong.load()
    with pytest.raises(SessionStoreError):
        wrong.save(b"replacement")
    state = device.read(device.slot)
    for offset in (0, 16, 47, 83):
        modified = bytearray(state)
        modified[offset] ^= 1
        device.update(device.slot, bytes(modified))
        with pytest.raises(SessionStoreError):
            SessionStore(directory, device).load()


def test_directory_rollback_cannot_restore_spent_balance(directory: Path) -> None:
    device = MemoryKeyStore()
    store = SessionStore(directory, device)
    store.save(b"before")
    (old,) = directory.iterdir()
    snapshot = old.read_bytes()
    store.save(b"after")
    (new,) = directory.iterdir()
    new.unlink()
    old.write_bytes(snapshot)
    old.chmod(0o600)
    with pytest.raises(SessionStoreError):
        SessionStore(directory, device).load()
    with pytest.raises(SessionStoreError):
        store.save(b"overwrite")


def test_only_one_writer_can_commit_a_version(directory: Path) -> None:
    device = MemoryKeyStore()
    SessionStore(directory, device).save(b"initial")
    stale = SessionStore(directory, device)
    with pytest.raises(SessionStoreError):
        stale.save(b"blind")
    assert stale.load() == b"initial"
    workers = [SessionStore(directory, device) for _ in range(4)]
    for worker in workers:
        assert worker.load() == b"initial"

    def write(i: int) -> int | None:
        try:
            workers[i].save(bytes([i]))
        except SessionStoreError:
            return None
        return i

    with ThreadPoolExecutor(max_workers=4) as pool:
        committed = [i for i in pool.map(write, range(4)) if i is not None]
    assert len(committed) == 1
    with pytest.raises(SessionStoreError):
        stale.save(b"superseded")
    assert stale.load() == bytes(committed)
    stale.save(b"next")
    assert SessionStore(directory, device).load() == b"next"


@pytest.mark.parametrize("fault", ["drop", "before", "after"])
def test_interrupted_keychain_commit_recovers_one_complete_snapshot(
    directory: Path, fault: str
) -> None:
    device = Device()
    store = SessionStore(directory, device)
    store.save(b"previous")
    device.fault = fault
    with pytest.raises(SessionStoreError):
        store.save(b"next")
    device.fault = None
    reopened = SessionStore(directory, device)
    assert reopened.load() == (b"next" if fault == "after" else b"previous")
    reopened.save(b"recovered")
    assert SessionStore(directory, device).load() == b"recovered"


def test_staging_io_failure_leaves_old_snapshot(
    directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    device = MemoryKeyStore()
    store = SessionStore(directory, device)
    store.save(b"committed")

    def interrupted(_: int) -> None:
        raise OSError

    with monkeypatch.context() as context:
        context.setattr(os, "fsync", interrupted)
        with pytest.raises(SessionStoreError):
            store.save(b"incomplete")
    assert len(list(directory.iterdir())) == 1
    assert SessionStore(directory, device).load() == b"committed"
