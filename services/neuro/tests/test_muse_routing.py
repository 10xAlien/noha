"""Offline Muse routing with synthetic vectors and genuine local signatures."""

import sys
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from noha import protocol as p
from noha import replay
from noha.loopback import ORIGIN
from noha.receipt import Receipt
from noha.recordings import Recordings, RecordingsError
from noha.replay_vault import ReplayVault
from noha.vault.gate import Credential
from noha.vault.keystore import MemoryKeyStore
from noha.vault.session_store import SessionStore
from pydantic import ValidationError


class SyntheticMuse(Recordings):
    muse = True

    def __init__(self):
        super().__init__()
        self.calls = []
        self.base = np.random.default_rng(480).normal(size=64)

    def available(self, person):
        assert person in range(1, 13)
        return [1, 2, 3, 4] if person in (2, 5, 12) else [1, 2]

    def preview_signal(self, person):
        return [replay.summarize(np.zeros((4, replay.WINDOW)))]

    def preview(self, person):
        self.calls.append(("preview", person))
        counts = p.Channels[int](AF7=15, AF8=15, TP9=15, TP10=15)
        return p.EnrollmentQuality(
            mode="replay", first=15, second=15, required=15, total=15, perChannel=counts
        )

    def enroll(self, person, device):
        self.calls.append(("enroll", person))
        self.summaries = [replay.summarize(np.zeros((4, replay.WINDOW)))]
        return Credential.enroll(np.stack([self.base, self.base]), device)

    def sign(self, credential, device, person, minute, digest):
        self.calls.append(("sign", person, minute))
        return credential.sign(-self.base if person == 3 else self.base, device, digest)

    def reissue(self, credential, device, person, minute, new_device):
        self.calls.append(("reissue", person, minute))
        return credential.reissue(self.base, device, np.stack([self.base] * 2), new_device)


@pytest.fixture
def muse(tmp_path, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Muse requested another recording source or the blink trial")

    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.delenv("NOHA_VAULT_DIR", raising=False)
    monkeypatch.delenv("NOHA_TRIAL", raising=False)
    monkeypatch.setenv("NOHA_MUSE", "1")
    monkeypatch.delenv("NOHA_TESTNET", raising=False)
    monkeypatch.setattr(replay, "_summaries", unexpected)
    monkeypatch.setattr(replay, "_trial", unexpected)
    monkeypatch.setattr(replay, "ROOT", tmp_path)
    source = SyntheticMuse()
    monkeypatch.setitem(
        sys.modules, "noha.muse_recordings", SimpleNamespace(MuseRecordings=lambda: source)
    )
    return source


def test_muse_has_no_network_trial_or_unrelated_eeg(muse, tmp_path):
    headers = {"Origin": ORIGIN, "X-Noha-Vault": "1"}
    with TestClient(
        replay.create_app(), base_url="http://localhost", headers=headers
    ) as client:
        assert client.get("/health").json()["chain"] is False
        assert client.get("/vault/testnet").status_code == 404
        assert client.post("/vault/testnet/pay", json={}).status_code == 404
        state = client.get("/vault").json()
        assert state["muse"] and not state["local"] and not state["testnet"]
        assert state["defaultPerson"] == 5
        assert state["minutes"] == [1, 2, 3, 4]
        assert state["owner"] is None and not state["persistent"]

        def change(op, code=200, **params):
            revision = client.get("/vault").json()["revision"]
            response = client.post(f"/vault/{op}", json={"revision": revision, **params})
            assert response.status_code == code, response.text
            return response.json()

        for person in (0, 13, 46):
            change("preview", 422, person=person)
            change("enroll", 422, person=person)
        assert muse.calls == []
        for person in range(1, 13):
            assert change("preview", person=person)["first"] == 15
        enrolled = change("enroll", person=1)
        assert enrolled["minutes"] == [1, 2]
        assert enrolled["owner"] == 1
        with client.websocket_connect("ws://localhost/ws") as ws:
            assert "HEROIC Muse 2" in ws.receive_json()["data"]["labels"][0]
            assert ws.receive_json()["type"] == "eeg.quality"
        change("unlock", 422, person=1, minute=3)
        change("unlock", 422, person=46, minute=1)
        change("reissue", 422, minute=4)
        assert muse.calls[-1] == ("enroll", 1)
        unlocked = change("unlock", person=1, minute=1)
        order = {"person": 1, "recipient": "Ada", "amount": "1.50"}
        change("sign", 409, minute=1, **order)
        change("sign", 422, minute=3, **order)
        assert muse.calls[-1] == ("sign", 1, 1)
        paid = change("sign", minute=2, **order)
        assert muse.calls[-1] == ("sign", 1, 2)
        assert paid["unlockedUntil"] is None and paid["account"]["balances"]["XLM"] == "498.50"
        key = paid["lastProof"]["id"]
        proof = Receipt.model_validate(client.get(f"/vault/receipts/{key}").json())
        assert proof.verify(enrolled["account"]["credentialId"]).id == key
        assert proof.instruction.minute == 2
        assert proof.instruction.unlock == unlocked["lastProof"]["id"]
        change("enroll", 409, person=12)
        assert client.get("/vault").json()["account"] == paid["account"]
        assert client.get(f"/vault/receipts/{key}").status_code == 200
        change("unlock", person=1, minute=1)
        changed = change("enroll", person=12)
        assert changed["owner"] == 12 and changed["minutes"] == [1, 2, 3, 4]
        assert changed["unlockedUntil"] is None
        assert client.get(f"/vault/receipts/{key}").status_code == 404
        change("unlock", 422, person=1, minute=3)
        change("unlock", 422, person=12, minute=5)
        change("unlock", 403, person=3, minute=1)
        assert muse.calls[-1] == ("sign", 3, 1)
        change("unlock", person=12, minute=3)
        signed = change("sign", minute=4, **{**order, "person": 12})
        assert signed["usedMinutes"] == [4]
        change("sign", 409, minute=4, **{**order, "person": 12})
        restored = change("restore")
        assert restored["owner"] == 12 and restored["minutes"] == [1, 2, 3, 4]
        assert restored["unlockedUntil"] is None
        issued = change("reissue", minute=4)
        assert muse.calls[-2:] == [("reissue", 12, 4), ("sign", 12, 4)]
        assert issued["account"]["credentialId"] == changed["account"]["credentialId"]
        change("unlock", person=12, minute=1)
        change("sign", 403, minute=2, **{**order, "person": 3})
        blocked = client.get("/vault").json()
        assert blocked["unlockedUntil"] is None
        assert blocked["account"]["balances"] == signed["account"]["balances"]
    (journal,) = (tmp_path / ".cache" / "replay-transactions").glob("*.md")
    assert key in journal.read_text() and "No ledger submissions" in journal.read_text()


def test_muse_rejects_personal_imports(muse, tmp_path, monkeypatch):
    monkeypatch.setenv("NOHA_RECORDINGS", str(tmp_path))
    with pytest.raises(ValueError, match="NOHA_MUSE"):
        replay.create_app()


def test_muse_testnet_requires_explicit_opt_in(muse, monkeypatch):
    monkeypatch.setenv("NOHA_TESTNET", "1")
    headers = {"Origin": ORIGIN, "X-Noha-Vault": "1"}
    with TestClient(
        replay.create_app(), base_url="http://localhost", headers=headers
    ) as client:
        assert client.get("/health").json()["chain"] is True
        assert client.get("/vault/testnet").json()["phase"] == "idle"
        state = client.get("/vault").json()
        assert state["muse"] and not state["local"] and state["testnet"]
        with client.websocket_connect("ws://localhost/ws") as ws:
            label = ws.receive_json()["data"]["labels"][0]
            assert "HEROIC Muse 2" in label and "Stellar testnet" in label
            assert "blink" not in label


def test_muse_review_uses_paired_readings_and_consumes_presence(muse, tmp_path):
    from noha.intent import testnet_digest
    from stellar_sdk import StrKey

    vault = ReplayVault(muse, tmp_path)
    vault.testnet = True
    enrollment = vault.change("enroll", p.DayOne(revision=vault.revision, person=5))
    vault.change("unlock", p.ReturnReading(revision=vault.revision, person=5, minute=3))
    payment = p.TestnetPayment(
        revision=vault.revision,
        network="testnet",
        session="ab" * 16,
        commitment=enrollment.account.credentialId,
        action="heartbeat-and-pay",
        amount="1.00",
        wallet=StrKey.encode_contract(bytes([1]) * 32),
        payer=StrKey.encode_ed25519_public_key(bytes([2]) * 32),
        heartbeat=3,
        minute=4,
    )
    for minute in (1, 2, 3, 5):
        with pytest.raises(HTTPException):
            vault.check_review(payment.model_copy(update={"minute": minute}))
    for rule in (0, 1):
        digest = testnet_digest(payment.wallet, payment.payer, rule, -123 - rule, 42)
        vault.network_proof(payment, rule, -123 - rule, 42, digest.hex())
    assert muse.calls[-2:] == [("sign", 5, 3), ("sign", 5, 4)]
    assert vault.snapshot().unlockedUntil is None
    with pytest.raises(HTTPException):
        vault.check_review(payment)


def test_muse_cannot_fall_back_to_a_different_adapter(muse):
    muse.muse = False
    with pytest.raises(ValueError, match="replay source"):
        replay.create_app()


def test_source_isolation_and_restart(muse, tmp_path, monkeypatch):
    keys = MemoryKeyStore()
    directory = tmp_path.resolve() / "private"

    def boot(source):
        return ReplayVault(source, tmp_path, SessionStore(directory, keys))

    first = boot(muse)
    enrolled = first.change("enroll", p.DayOne(revision=first.revision, person=1))
    second = boot(muse)
    assert second.snapshot().minutes == [1, 2]
    assert second.snapshot().owner == 1
    restored = second.change("restore", p.VaultChange(revision=second.revision))
    assert restored.account.credentialId == enrolled.account.credentialId
    with pytest.raises(ValueError, match="separate vault"):
        boot(Recordings())
    monkeypatch.setenv("NOHA_RECORDINGS", str(tmp_path))
    with pytest.raises(ValueError, match="separate vault"):
        boot(Recordings())
    # Even a caller that bypasses the disabled HTTP routes cannot request a network proof.
    with pytest.raises(HTTPException, match="offline"):
        second.check_review(None)
    assert second.active.muse
    second.active.owner = 46
    with pytest.raises(HTTPException, match="storage"):
        second.change("restore", p.VaultChange(revision=second.revision))
    assert boot(muse).snapshot().owner == 1


def test_untagged_snapshots_are_non_muse_and_reject_cross_source_load(muse, tmp_path):
    public = Recordings()
    vault = ReplayVault(public, tmp_path)
    expected = vault.snapshot()
    assert not expected.muse and expected.defaultPerson == 46
    data = expected.model_dump()
    del data["muse"]
    with pytest.raises(ValidationError):
        p.VaultSnapshot.model_validate(data)
    other = ReplayVault(muse, tmp_path)
    other.change("enroll", p.DayOne(revision=other.revision, person=2))
    legacy = other.active.model_copy(update={"owner": 46}).model_dump_json(exclude={"muse"})
    store = SimpleNamespace(load=lambda: legacy.encode())
    assert ReplayVault(public, tmp_path, store).snapshot().owner == 46
    with pytest.raises(ValueError, match="separate vault"):
        ReplayVault(muse, tmp_path, store)


@pytest.mark.parametrize("bad", [[], [1], [1, 1], [True, 2], [1, 2, 5]])
def test_muse_rejects_ambiguous_readings(muse, tmp_path, bad):
    muse.available = lambda _: bad
    with pytest.raises(RecordingsError):
        ReplayVault(muse, tmp_path)
