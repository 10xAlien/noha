"""Local Muse S replay adapter and return-probe isolation."""

import os
from unittest.mock import Mock

import numpy as np
import pytest
from fastapi import HTTPException
from noha import muse_field, muse_personal
from noha import protocol as p
from noha.muse_recordings import MuseRecordings
from noha.replay_vault import ReplayVault
from noha.vault.gate import UnlockError


@pytest.fixture
def field(monkeypatch):
    for key in ("NOHA_RECORDINGS", "NOHA_MUSE_V4", "NOHA_MUSE_V5", "NOHA_MUSE_V6"):
        monkeypatch.delenv(key, raising=False)
    for key in ("NOHA_MUSE", "NOHA_MUSE_V7", "NOHA_OFFLINE"):
        monkeypatch.setenv(key, "1")
    monkeypatch.setenv("NOHA_TESTNET", "0")


def test_personal_profile_rejects_incompatible_configuration(field, monkeypatch):
    assert muse_field.enabled()
    for key, value in [
        ("NOHA_TESTNET", "1"),
        ("NOHA_MUSE_V6", "1"),
        ("NOHA_OFFLINE", "0"),
        ("NOHA_RECORDINGS", "local"),
        ("NOHA_MUSE_V7", "2"),
    ]:
        with monkeypatch.context() as ctx:
            ctx.setenv(key, value)
            with pytest.raises(ValueError):
                muse_field.enabled()
    muse_personal.verify_profile()
    monkeypatch.setattr(muse_personal, "MANIFEST_HASH", "0" * 64)
    with pytest.raises(ValueError, match="manifest"):
        muse_personal.verify_profile()


def test_personal_cache_requires_lab_and_panel_files(field, monkeypatch):
    seen = set()

    def read(pin):
        seen.add(pin.file)
        if pin.file == "UN_117_Lab2.bin":
            raise ValueError("Incomplete prefix")

    monkeypatch.setattr(muse_field, "_local", read)
    monkeypatch.setattr(muse_personal.universe, "_local", read)
    with pytest.raises(ValueError, match="Lab 2"):
        muse_field.verify_cache()
    assert "UN_117_Lab2.bin" in seen and "UN_103_Lab1.bin" in seen


def test_probe_never_selects_its_own_enrollment(field, monkeypatch):
    from noha import muse_reference

    loader = Mock(return_value=(np.ones((24, 4, 1024)), np.ones((24, 4, 1024))))
    source = Mock(read=loader)
    model = Mock()
    bank = Mock(return_value=[])
    monkeypatch.setattr(muse_reference, "references", bank)
    monkeypatch.setattr(muse_personal.muse_v7, "describe", Mock(return_value=np.ones(5)))
    monkeypatch.setattr(
        muse_personal.muse_v7.PersonalMuse, "calibrate", Mock(return_value=model)
    )
    encoder = muse_personal.PersonalField(source)
    probe = np.zeros((24, 4, 1024))
    with pytest.raises(UnlockError):
        encoder.probe(probe)
    encoder.bind(117)
    encoder.enroll(loader.return_value)
    encoder.probe(probe)
    bank.assert_called_once_with(117)
    model.probe.assert_called_once_with(probe)
    assert all(c.args == (117, 1) for c in loader.mock_calls)
    encoder.bind(112)
    encoder.probe(probe)
    bank.assert_called_with(112)
    with pytest.raises(UnlockError):
        encoder.probe(probe[1:])


@pytest.mark.slow
@pytest.mark.skipif(
    os.getenv("NOHA_TEST_PERSONAL") != "1",
    reason="Opt in to offline v7 replay with UNIVERSE cached",
)
@pytest.mark.parametrize("person", [101, 117, 123])
def test_replay_guarded_field_restore_and_wrong_signer(field, person):
    journal = muse_field.ROOT / ".cache" / "unified" / "v7"
    vault = ReplayVault(MuseRecordings(), journal, guarded=True, headset=True)
    other = 117 if person == 101 else 101
    assert vault.snapshot().museProfile == "v7"
    before = vault.change("enroll", p.DayOne(revision=vault.revision, person=person))

    def unlock(owner):
        return vault.change(
            "unlock", p.ReturnReading(revision=vault.revision, person=owner, minute=1)
        )

    def sign(owner):
        return vault.change(
            "sign",
            p.LocalTransfer(
                revision=vault.revision, person=owner, minute=2, amount="2.50", recipient="Leo"
            ),
        )

    with pytest.raises(HTTPException) as wrong:
        unlock(other)
    assert wrong.value.status_code == 403
    assert unlock(person).unlockedUntil
    with pytest.raises(HTTPException) as wrong:
        sign(other)
    assert wrong.value.status_code == 403
    assert not vault.snapshot().unlockedUntil
    after = vault.change("restore", p.VaultChange(revision=vault.revision))
    assert after.account.credentialId == before.account.credentialId
    assert unlock(person).unlockedUntil
    paid = sign(person)
    assert paid.account.balances["XLM"] == "497.50"
    assert paid.account.history[0].detail.startswith("Guarded V2")
    assert not paid.unlockedUntil
    print(person, vault.journal)
    restored = vault.change("restore", p.VaultChange(revision=vault.revision))
    assert restored.account.credentialId == before.account.credentialId
    assert restored.account.balances["XLM"] == "497.50"
    lab = vault.change(
        "unlock", p.ReturnReading(revision=vault.revision, person=person, minute=3)
    )
    assert lab.unlockedUntil
    assert lab.lastProof.commitment == paid.lastProof.commitment
    with pytest.raises(HTTPException, match="same visit"):
        sign(person)
    rerun = vault.change(
        "sign",
        p.LocalTransfer(
            revision=vault.revision, person=person, minute=4, amount="3.00", recipient="Ada"
        ),
    )
    assert rerun.account.balances["XLM"] == "494.50"
    assert rerun.lastProof.commitment == paid.lastProof.commitment
    assert not rerun.unlockedUntil
