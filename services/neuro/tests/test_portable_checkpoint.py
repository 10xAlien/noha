"""Local recovery continuity across deletion, restart, replacement and cooldown."""

import numpy as np
import pytest
from fastapi import HTTPException
from noha import protocol as p
from noha.passkey import Passkey
from noha.recordings import Recordings
from noha.replay_vault import ClearVault, ImportKit, ReplayVault, Stored
from noha.vault import portable
from noha.vault.gate import Credential
from noha.vault.keystore import KeyStoreError, MemoryKeyStore
from noha.vault.session_store import Checkpoint, SessionStore, SessionStoreError, StaleArchive


class SyntheticReadings(Recordings):
    vector = np.random.default_rng(1).normal(size=64)

    def enroll(self, person, device):
        return Credential.enroll([self.vector, self.vector], device)

    def sign(self, credential, device, person, minute, digest):
        return credential.sign(self.vector if person == 46 else -self.vector, device, digest)

    def reissue(self, credential, device, person, minute, new):
        return credential.reissue(self.vector, device, [self.vector, self.vector], new)


class Installation:
    def __init__(self, directory, persistent):
        self.directory = directory
        self.keys = MemoryKeyStore() if persistent else None
        self.now = 1_700_000_000_000
        self.restart()

    def restart(self):
        if self.keys is None and hasattr(self, "vault"):
            return
        store = SessionStore(self.directory / "local", self.keys) if self.keys else None
        self.vault = ReplayVault(
            SyntheticReadings(), self.directory / "journal", store, lambda: self.now
        )

    def change(self, op, cls=p.VaultChange, **kwargs):
        return self.vault.change(op, cls(revision=self.vault.revision, **kwargs))

    def unlock(self, person=46):
        return self.change("unlock", p.ReturnReading, person=person, minute=4)

    def export(self):
        return self.vault.export(p.VaultChange(revision=self.vault.revision))

    def erase(self):
        return self.change(
            "erase",
            ClearVault,
            commitment=self.vault.active.wallet.credentialId,
            confirm="DELETE",
        )


@pytest.fixture(params=[False, True], ids=["volatile", "protected"])
def install(request, tmp_path, monkeypatch):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    current = Installation(tmp_path.resolve(), request.param)
    current.change("enroll", p.DayOne, person=46)
    current.unlock()
    return current


def refused(install, kit):
    with pytest.raises(HTTPException, match="signer was replaced") as error:
        install.change("import", ImportKit, **kit)
    assert error.value.status_code == 409
    assert install.vault.active is None
    assert install.vault.snapshot().unlockedUntil is None


def test_latest_backup_survives_rewrap_but_revocation_sticks(install):
    original = install.export()
    install.change("revoke")
    current = install.export()
    install.change("restore")
    install.unlock()
    install.erase()
    for _ in range(2):
        install.restart()
        refused(install, original)
        restored = install.change("import", ImportKit, **current)
        assert "agent-revoked" in restored.account.rules
        assert restored.request is None and restored.unlockedUntil is None
        install.unlock()
        install.erase()
    assert current["code"] not in install.vault.journal.read_text()


def test_replaced_signer_stays_retired_after_deleting_replacement(install):
    original = install.export()
    old = install.vault.active.wallet.credentialId
    install.change("enroll", p.DayOne, person=46)
    new = install.unlock().account.credentialId
    assert new != old
    current = install.export()
    install.erase()
    install.restart()
    refused(install, original)
    assert install.change("import", ImportKit, **current).account.credentialId == new


def test_new_issuance_cannot_be_rolled_back_even_at_same_timestamp(install):
    original = install.export()
    first = install.vault.active.wallet.model_dump()
    install.change("reissue", p.ReadingMinute, minute=5)
    install.unlock()
    assert install.vault.active.wallet.model_dump() == first
    current = install.export()
    install.erase()
    install.restart()
    refused(install, original)
    install.change("import", ImportKit, **current)
    assert install.unlock().unlockedUntil


def test_import_restart_and_local_restore_cannot_clear_lockout(install):
    kit = install.export()
    for _ in range(3):
        with pytest.raises(HTTPException) as err:
            install.unlock(person=47)
        assert err.value.status_code == 403
    install.now += 15_000
    install.restart()
    with pytest.raises(HTTPException) as err:
        install.change("import", ImportKit, **kit)
    assert err.value.status_code == 409
    with pytest.raises(HTTPException) as err:
        install.erase()
    assert err.value.status_code == 409
    install.change("restore")
    install.restart()
    with pytest.raises(HTTPException) as err:
        install.unlock()
    assert err.value.status_code == 429
    install.now += 15_000
    install.unlock()
    install.erase()
    assert install.change("import", ImportKit, **kit).unlockedUntil is None


def test_archive_code_does_not_authorize_local_policy_changes(install):
    kit = install.export()
    install.erase()
    install.restart()
    raw = portable.open_kit(**kit)
    for key in ("balance", "agentBudget", "pending", "passkey", "failures", "retry"):
        copy = Stored.model_validate_json(raw)
        if key == "balance":
            copy.wallet.balances["XLM"] = "800.00"
        elif key == "agentBudget":
            copy.wallet.agentBudget = "900.00"
        elif key == "pending":
            copy.pending = None
        elif key == "passkey":
            copy.passkey = Passkey(credential="00", key="11", counter=10)
        else:
            setattr(copy, key, 1)
        archive, code = portable.seal(copy.model_dump_json().encode())
        refused(install, {"archive": archive, "code": code})
    install.change("import", ImportKit, **kit)


def test_import_rechecks_after_empty_active_empty_race(tmp_path):
    directory = tmp_path.resolve() / "state"
    keys = MemoryKeyStore()
    idle, active = (SessionStore(directory, keys) for _ in range(2))
    assert idle.load() is active.load() is None
    signer = bytes.fromhex("12" * 32)
    old, latest = Checkpoint(signer, bytes(32)), Checkpoint(signer, bytes([1]) * 32)
    active.save(b"newer")
    active.erase(checkpoint=latest)
    assert not list(directory.iterdir())
    with pytest.raises(StaleArchive):
        idle.save(b"rolled back", incoming=old)
    assert not list(directory.iterdir())
    idle.save(b"restored", incoming=latest)
    assert SessionStore(directory, keys).load() == b"restored"
    # A different location can only enforce its own history.
    other = SessionStore(tmp_path.resolve() / "different", keys)
    other.save(b"other", incoming=old)
    assert other.load() == b"other"


def test_checkpoint_io_failure_preserves_active_state(tmp_path, monkeypatch):
    directory = tmp_path.resolve() / "state"
    keys = MemoryKeyStore()
    store = SessionStore(directory, keys)
    store.save(b"original")
    checkpoint = Checkpoint(bytes(32), bytes(32))

    def unavailable(*_):
        raise KeyStoreError

    with monkeypatch.context() as ctx:
        ctx.setattr(keys, "create", unavailable)
        with pytest.raises(SessionStoreError):
            store.erase(checkpoint=checkpoint)
        with pytest.raises(SessionStoreError):
            store.save(b"new", replacing=Checkpoint(checkpoint.signer))
        assert store.load() == b"original"
    store.erase(checkpoint=checkpoint)
    assert store.load() is None
    read = keys.read

    def fail_checkpoint(slot):
        if slot != store._slot:
            raise KeyStoreError
        return read(slot)

    with monkeypatch.context() as ctx:
        ctx.setattr(keys, "read", fail_checkpoint)
        with pytest.raises(SessionStoreError):
            store.save(b"unverified", incoming=checkpoint)
    assert store.load() is None


def test_guarded_reopen_and_frozen_archive_require_the_paired_wallet(tmp_path, monkeypatch):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    keys = MemoryKeyStore()
    path = tmp_path.resolve() / "guarded"

    def start(*, guarded=True, headset=True):
        return ReplayVault(
            SyntheticReadings(),
            tmp_path / "journal",
            SessionStore(path, keys),
            guarded=guarded,
            headset=headset,
        )

    wallet = start()
    created = wallet.change("enroll", p.DayOne(revision=wallet.revision, person=46))
    assert {"guarded-v2", "paired-local"} <= set(created.account.rules)
    assert not created.account.history
    for guarded, headset in ((False, False), (True, False), (False, True)):
        with pytest.raises(ValueError, match="paired Guarded wallet"):
            start(guarded=guarded, headset=headset)
    wallet = start()
    wallet.change("freeze", p.VaultChange(revision=wallet.revision))
    wallet.change("unlock", p.ReturnReading(revision=wallet.revision, person=46, minute=4))
    kit = wallet.export(p.VaultChange(revision=wallet.revision))
    wallet.change(
        "erase",
        ClearVault(
            revision=wallet.revision, commitment=created.account.credentialId, confirm="DELETE"
        ),
    )
    for guarded, headset in ((False, False), (True, False), (False, True)):
        other = start(guarded=guarded, headset=headset)
        with pytest.raises(HTTPException, match="paired Guarded wallet") as error:
            other.change("import", ImportKit(revision=other.revision, **kit))
        assert error.value.status_code == 409
        assert other.active is None

    restored = start()
    state = restored.change("import", ImportKit(revision=restored.revision, **kit))
    assert "frozen" in state.account.rules and state.unlockedUntil is None
    with pytest.raises(HTTPException, match="fresh EEG"):
        restored.change("resume", p.VaultChange(revision=state.revision))
    restored.change("unlock", p.ReturnReading(revision=restored.revision, person=46, minute=4))
    state = restored.change("resume", p.VaultChange(revision=restored.revision))
    assert "frozen" not in state.account.rules
    assert {"guarded-v2", "paired-local"} <= set(start().snapshot().account.rules)


def test_ordinary_import_upgrades_policy_after_checkpoint_validation(install):
    kit = install.export()
    install.erase()
    install.vault.guarded = True
    imported = install.change("import", ImportKit, **kit)
    assert "guarded-v2" in imported.account.rules
    install.unlock()
    guarded = install.export()
    install.erase()
    refused(install, kit)
    install.vault.guarded = False
    with pytest.raises(HTTPException, match="Guarded wallet"):
        install.change("import", ImportKit, **guarded)
    assert install.vault.active is None
