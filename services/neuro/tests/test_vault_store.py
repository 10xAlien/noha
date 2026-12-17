"""Local files and fake device state only. Never call a user's Keychain."""

import os
import stat
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import numpy as np
import pytest
from noha.vault import keystore
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential
from noha.vault.keystore import KeyStoreError, MacKeychain, MemoryKeyStore
from noha.vault.store import LocalVault, Locked, VaultError
from numpy.typing import NDArray

type Matrix = NDArray[np.float64]
PROFILE = DayProfile(1.6)


@pytest.fixture(autouse=True)
def no_keychain(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_: object) -> None:
        pytest.fail("Unexpected native Keychain call")

    monkeypatch.setattr(keystore, "_native", forbidden)


@pytest.fixture
def directory(tmp_path: Path) -> Path:
    return tmp_path.resolve() / "research"


def _data() -> tuple[Matrix, Matrix]:
    rng = np.random.default_rng(49)
    axis = rng.normal(size=64)
    return axis + 0.05 * rng.normal(size=(2, 64)), axis + 0.05 * rng.normal(size=64)


class _Device(MemoryKeyStore):
    """Observe the fake device's persistence boundary without publishing secrets."""

    slot = b""
    updates = 0
    drop = 0

    def create(self, slot: bytes, state: bytes) -> None:
        super().create(slot, state)
        self.slot = slot

    def update(self, slot: bytes, state: bytes) -> None:
        self.updates += 1
        if self.drop != self.updates:
            super().update(slot, state)


def test_default_inert_and_no_fallback(
    directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    LocalVault(directory)
    assert not directory.exists()
    adapter = MacKeychain()
    monkeypatch.setattr(keystore, "sys", SimpleNamespace(platform="linux"))
    with pytest.raises(KeyStoreError):
        adapter.read(bytes(32))

    def unavailable() -> None:
        raise OSError

    monkeypatch.setattr(keystore, "sys", SimpleNamespace(platform="darwin"))
    monkeypatch.setattr(keystore, "_native", unavailable)
    with pytest.raises(KeyStoreError):
        adapter.create(bytes(32), bytes(keystore.STATE_BYTES))
    assert not directory.exists()


def test_adapter_routes_binary_values_only_to_simulated_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = MemoryKeyStore()

    def simulate(operation: keystore.Operation, slot: bytes, state: bytes | None) -> bytes:
        if operation == "read":
            return fake.read(slot)
        if operation == "delete":
            fake.delete(slot)
        elif state is None:
            pytest.fail("Missing state")
        elif operation == "create":
            fake.create(slot, state)
        else:
            fake.update(slot, state)
        return b""

    monkeypatch.setattr(keystore, "sys", SimpleNamespace(platform="darwin"))
    monkeypatch.setattr(keystore, "_item", simulate)
    key = bytes(32)
    state = bytes(range(keystore.STATE_BYTES))
    adapter = MacKeychain()
    adapter.create(key, state)
    assert adapter.read(key) == state
    with pytest.raises(KeyStoreError):
        adapter.create(key, state)
    adapter.update(key, state[::-1])
    assert adapter.read(key) == state[::-1]
    adapter.delete(key)
    with pytest.raises(KeyStoreError):
        adapter.read(key)


def test_reject_unsafe_inputs_before_enrollment(directory: Path) -> None:
    keys = MemoryKeyStore()
    sessions, _ = _data()
    for invalid in (Path("/"), Path("relative"), directory / ".." / "other"):
        with pytest.raises(VaultError):
            LocalVault(invalid, keys)
    vault = LocalVault(directory, keys)
    for limit in (0, 256, True):
        with pytest.raises(VaultError):
            vault.enroll(sessions, profile=PROFILE, max_failures=limit)
    with pytest.raises(VaultError):
        vault.enroll(sessions, profile=cast(DayProfile, "legacy"))
    assert not directory.exists()
    other = directory.parent / "other"
    other.mkdir(mode=0o700)
    directory.symlink_to(other, target_is_directory=True)
    for where in (directory, directory / "nested"):
        with pytest.raises(VaultError):
            LocalVault(where, keys).enroll(sessions, profile=PROFILE)
    assert not list(other.iterdir())
    directory.unlink()
    directory.mkdir()
    directory.chmod(0o750)
    with pytest.raises(VaultError):
        vault.enroll(sessions, profile=PROFILE)


def test_refuse_links_and_nonregular_files(directory: Path) -> None:
    sessions, probe = _data()
    vault = LocalVault(directory, MemoryKeyStore())
    directory.mkdir(mode=0o700)
    file = directory / "proof.vault"
    other = directory / "unrelated"
    other.write_bytes(bytes(4252))
    other.chmod(0o600)
    for kind in ("symlink", "hardlink", "pipe", "unrelated"):
        if kind == "symlink":
            file.symlink_to(other)
        elif kind == "hardlink":
            file.hardlink_to(other)
        elif kind == "pipe":
            os.mkfifo(file)
        else:
            file.write_bytes(other.read_bytes())
            file.chmod(0o600)
        with pytest.raises(VaultError):
            vault.enroll(sessions, profile=PROFILE)
        with pytest.raises(VaultError):
            vault.prove(probe, expected_commitment=bytes(32))
        with pytest.raises(VaultError):
            vault.delete()
        file.unlink()
        assert other.read_bytes() == bytes(4252)


@pytest.mark.slow
def test_reopen_offline_challenge_and_delete(directory: Path) -> None:
    keys = _Device()
    sessions, probe = _data()
    commitment = LocalVault(directory, keys).enroll(sessions, profile=PROFILE)
    file = directory / "proof.vault"
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    contents = file.read_bytes()
    assert len(contents) == 4252 and list(directory.iterdir()) == [file]
    assert commitment not in contents and keys.read(keys.slot)[:32] not in contents
    assert all(row.tobytes() not in contents for row in sessions)
    del sessions
    with pytest.raises(VaultError):
        LocalVault(directory, MemoryKeyStore()).prove(probe, expected_commitment=commitment)
    with pytest.raises(VaultError):
        LocalVault(directory, keys).prove(probe, expected_commitment=bytes(32))
    first = LocalVault(directory, keys).prove(probe, expected_commitment=commitment)
    second = LocalVault(directory, keys).prove(probe, expected_commitment=commitment)
    assert first.challenge != second.challenge and first.signature != second.signature
    assert first.commitment == second.commitment == commitment
    assert file.read_bytes() == contents
    first.verify(expected_commitment=commitment, expected_challenge=first.challenge)
    for invalid in (
        second,
        replace(first, commitment=bytes(32)),
        replace(first, signature=second.signature),
        replace(first, public_key=bytes(1312)),
    ):
        with pytest.raises(VaultError):
            invalid.verify(expected_commitment=commitment, expected_challenge=first.challenge)
    vault = LocalVault(directory, keys)
    vault.delete()
    assert not file.exists()
    with pytest.raises(KeyStoreError):
        keys.read(keys.slot)
    vault.delete()
    with pytest.raises(VaultError):
        vault.prove(probe, expected_commitment=commitment)


@pytest.mark.slow
def test_failures_survive_reopening_and_file_rollback(directory: Path) -> None:
    keys = MemoryKeyStore()
    sessions, probe = _data()
    vault = LocalVault(directory, keys)
    commitment = vault.enroll(sessions, profile=PROFILE, max_failures=2)
    file = directory / "proof.vault"
    old = file.read_bytes()
    with pytest.raises(VaultError):
        vault.prove(-probe, expected_commitment=commitment)
    vault.prove(probe, expected_commitment=commitment)
    for _ in range(2):
        with pytest.raises(VaultError) as error:
            LocalVault(directory, keys).prove(-probe, expected_commitment=commitment)
        assert type(error.value) is VaultError
    file.write_bytes(old)
    with pytest.raises(Locked):
        LocalVault(directory, keys).prove(probe, expected_commitment=commitment)
    with pytest.raises(VaultError):
        LocalVault(directory, keys).enroll(sessions, profile=PROFILE, max_failures=100)
    vault.delete()
    fresh = vault.enroll(sessions, profile=PROFILE)
    assert fresh != commitment
    file.write_bytes(old)
    for pin in (fresh, commitment):
        with pytest.raises(VaultError):
            vault.prove(probe, expected_commitment=pin)


@pytest.mark.slow
def test_file_or_counter_damage_fails_closed(directory: Path) -> None:
    keys = _Device()
    sessions, probe = _data()
    vault = LocalVault(directory, keys)
    pin = vault.enroll(sessions, profile=PROFILE)
    file = directory / "proof.vault"
    original = file.read_bytes()
    file.chmod(0o640)
    with pytest.raises(VaultError):
        vault.prove(probe, expected_commitment=pin)
    file.chmod(0o600)
    for bad in (original[:-1], original + b"\0", original[:51] + bytes(50) + original[101:]):
        file.write_bytes(bad)
        with pytest.raises(VaultError):
            vault.prove(probe, expected_commitment=pin)
    file.write_bytes(original)
    state = bytearray(keys.read(keys.slot))
    state[64] ^= 1
    keys.update(keys.slot, bytes(state))
    with pytest.raises(VaultError):
        vault.prove(probe, expected_commitment=pin)


@pytest.mark.slow
def test_parallel_failures_cannot_share_one_slot(directory: Path) -> None:
    sessions, probe = _data()
    keys = MemoryKeyStore()
    pin = LocalVault(directory, keys).enroll(sessions, profile=PROFILE)

    def denied(_: int) -> type[VaultError]:
        with pytest.raises(VaultError) as error:
            LocalVault(directory, keys).prove(-probe, expected_commitment=pin)
        return type(error.value)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(denied, range(6)))
    assert results.count(VaultError) == results.count(Locked) == 3
    with pytest.raises(Locked):
        LocalVault(directory, keys).prove(probe, expected_commitment=pin)


@pytest.mark.slow
def test_interrupted_attempt_is_reserved(
    directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    keys = MemoryKeyStore()
    sessions, probe = _data()
    vault = LocalVault(directory, keys)
    pin = vault.enroll(sessions, profile=PROFILE, max_failures=1)

    def interrupted(*_: object) -> None:
        raise KeyboardInterrupt

    with monkeypatch.context() as context:
        context.setattr(Credential, "sign", interrupted)
        with pytest.raises(KeyboardInterrupt):
            vault.prove(probe, expected_commitment=pin)
    with pytest.raises(Locked):
        LocalVault(directory, keys).prove(probe, expected_commitment=pin)


@pytest.mark.slow
def test_dropped_reservation_or_reset_cannot_release_proof(directory: Path) -> None:
    keys = _Device()
    sessions, probe = _data()
    vault = LocalVault(directory, keys)
    pin = vault.enroll(sessions, profile=PROFILE, max_failures=1)
    keys.drop = 1
    with pytest.raises(VaultError):
        vault.prove(probe, expected_commitment=pin)
    keys.drop = 3
    with pytest.raises(VaultError):
        vault.prove(probe, expected_commitment=pin)
    with pytest.raises(Locked):
        LocalVault(directory, keys).prove(probe, expected_commitment=pin)


@pytest.mark.slow
def test_no_publication_on_failure(directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sessions, _ = _data()
    keys = _Device()

    def unavailable(*_: object, **__: object) -> None:
        raise OSError

    with monkeypatch.context() as context:
        context.setattr(os, "link", unavailable)
        with pytest.raises(VaultError):
            LocalVault(directory, keys).enroll(sessions, profile=PROFILE)
    assert not list(directory.iterdir())
    assert len(keys.slot) == 32
    with pytest.raises(KeyStoreError):
        keys.read(keys.slot)
