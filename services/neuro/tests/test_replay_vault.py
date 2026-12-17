"""Exercise the local state machine with synthetic embeddings and real vault signatures."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Event

import numpy as np
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from noha import protocol as p
from noha import replay
from noha.recordings import Recordings
from noha.replay_vault import ReplayVault
from noha.vault.gate import Credential
from noha.vault.keystore import MemoryKeyStore
from noha.vault.session_store import SessionStore


class Vectors(Recordings):
    def __init__(self):
        super().__init__()
        self.base = np.random.default_rng(1).normal(size=64)

    def enroll(self, person, device):
        return Credential.enroll(np.stack([self.base, self.base]), device)

    def sign(self, credential, device, person, minute, digest):
        vector = self.base if person == 46 else -self.base
        return credential.sign(vector, device, digest)


@dataclass
class Clock:
    ms: int = 1700000000000

    def __call__(self):
        return self.ms


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def vault(tmp_path, monkeypatch, clock):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    result = ReplayVault(Vectors(), tmp_path, clock=clock)
    result.change("enroll", p.DayOne(revision=result.revision, person=46))
    return result


def unlock(vault, person=46):
    return vault.change(
        "unlock", p.ReturnReading(revision=vault.revision, person=person, minute=4)
    )


def order(vault, *, minute=5, amount="25.00", person=46):
    return p.LocalTransfer(
        revision=vault.revision, person=person, minute=minute, amount=amount, recipient="Ada"
    )


def test_receipt_reconstructs_exact_payment_and_consumes_reading(vault):
    before = unlock(vault)
    body = order(vault)
    paid = vault.change("sign", body)
    assert paid.usedMinutes == [5]
    assert paid.account.balances == {"XLM": "475.00"}
    receipt = vault.receipt(paid.lastProof.id)
    signer = before.account.credentialId
    assert receipt.verify(signer) == paid.lastProof
    assert receipt.instruction.recipient == before.account.contacts[0].address
    assert receipt.instruction.unlock == before.lastProof.id
    assert receipt.instruction.stroops == 250_000_000
    assert "device" not in paid.model_dump_json()
    with pytest.raises(ValueError, match="Signer"):
        receipt.verify("ab" * 32)
    for patch in ({"recipient": "Leo"}, {"stroops": 1}, {"minute": 2}, {"nonce": "ab" * 32}):
        changed = receipt.model_copy(deep=True)
        changed.instruction = receipt.instruction.model_copy(update=patch)
        with pytest.raises(ValueError, match="Instruction"):
            changed.verify(signer)
    for replayed in (body, order(vault)):
        with pytest.raises(HTTPException) as exc:
            vault.change("sign", replayed)
        assert exc.value.status_code == 409
    assert len(vault.snapshot().account.history) == 1
    another = vault.change("sign", order(vault, minute=3))
    assert another.lastProof.id != paid.lastProof.id
    assert another.account.balances["XLM"] == "450.00"


def test_mismatch_locks_and_retries_have_a_cooldown(vault, clock):
    unlock(vault)
    with pytest.raises(HTTPException) as err:
        vault.change("sign", order(vault, person=45))
    assert err.value.status_code == 403
    assert vault.snapshot().unlockedUntil is None
    with pytest.raises(HTTPException):
        vault.change("sign", order(vault))
    for _ in range(2):
        with pytest.raises(HTTPException):
            unlock(vault, 45)
    with pytest.raises(HTTPException) as err:
        unlock(vault)
    assert err.value.status_code == 429
    clock.ms += 30000
    assert unlock(vault).account.history == []


def test_recheck_expiry_during_signing_and_at_exact_boundary(vault, clock, monkeypatch):
    unlock(vault)
    sign = vault.readings.sign

    def slow(*args):
        result = sign(*args)
        clock.ms += 90001
        return result

    with monkeypatch.context() as ctx:
        ctx.setattr(vault.readings, "sign", slow)
        with pytest.raises(HTTPException, match="expired"):
            vault.change("sign", order(vault))
    assert vault.snapshot().account.history == []
    unlock(vault)
    clock.ms += 90000
    assert vault.change("sign", order(vault, amount="200.00")).account.spentToday == "200.00"
    with pytest.raises(HTTPException, match="limit"):
        vault.change("sign", order(vault, amount="0.0000001", minute=3))
    clock.ms += 1
    assert vault.snapshot().unlockedUntil is None
    with pytest.raises(HTTPException):
        vault.change("merchant", p.LocalMerchant(revision=vault.revision, name="Book shop"))


def test_pending_agent_order_is_pinned_and_single_use(vault):
    before = unlock(vault)
    request = before.request

    def pay(amount):
        return vault.change(
            "sign",
            p.LocalTransfer(
                revision=vault.revision,
                minute=5,
                person=46,
                amount=amount,
                recipient=request.merchant,
                agentId=request.id,
            ),
        )

    with pytest.raises(HTTPException):
        pay("85.00")
    paid = pay(request.amount)
    assert paid.account.balances["XLM"] == "414.00"
    assert paid.request is None
    assert vault.receipt(paid.lastProof.id).instruction.order == request.id
    unlock(vault)
    with pytest.raises(HTTPException):
        pay(request.amount)
    assert len(vault.snapshot().account.history) == 1


def test_process_restart_relocks_and_preserves_the_backup_and_receipts(
    tmp_path, clock, monkeypatch
):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    keys = MemoryKeyStore()
    path = tmp_path.resolve() / "desktop"

    def boot():
        return ReplayVault(Vectors(), tmp_path, SessionStore(path, keys), clock)

    first = boot()
    state = first.change("enroll", p.DayOne(revision=first.revision, person=46))
    signer = state.account.credentialId
    unlock(first)
    paid = first.change("sign", order(first))
    second = boot()
    assert second.snapshot().unlockedUntil is None
    assert second.snapshot().account.history == paid.account.history
    assert second.receipt(paid.lastProof.id).verify(signer) == paid.lastProof
    restored = second.change("restore", p.VaultChange(revision=second.revision))
    assert restored.account.credentialId == signer and restored.unlockedUntil is None
    assert unlock(boot()).lastProof.commitment == signer


def test_two_tabs_cannot_commit_the_same_request(vault, monkeypatch):
    unlock(vault)
    gate = Event()
    resume = Event()
    sign = vault.readings.sign

    def wait(*args):
        gate.set()
        assert resume.wait(5)
        return sign(*args)

    monkeypatch.setattr(vault.readings, "sign", wait)
    body = order(vault)
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(vault.change, "sign", body)
        try:
            assert gate.wait(5)
            with pytest.raises(HTTPException) as second:
                vault.change("sign", body)
            assert second.value.status_code == 409
        finally:
            resume.set()
        assert len(pending.result().account.history) == 1


def test_console_rejects_foreign_origins_and_raw_payloads(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("NOHA_RECORDINGS", str(tmp_path))
    monkeypatch.delenv("NOHA_VAULT_DIR", raising=False)
    monkeypatch.setenv("NOHA_TRIAL", "1")
    trusted = {"Origin": "http://127.0.0.1:3000", "X-Noha-Vault": "1"}
    with TestClient(replay.create_app(), base_url="http://localhost") as client:
        for headers in (
            {},
            {"Origin": trusted["Origin"]},
            {**trusted, "Origin": "https://example.org"},
        ):
            assert client.get("/vault", headers=headers).status_code == 403
        state = client.get("/vault", headers=trusted)
        assert state.headers["cache-control"] == "no-store"
        revision = state.json()["revision"]
        for illegal in ({"digest": "aa" * 32}, {"path": "/private/data"}, {"raw": [1, 2, 3]}):
            response = client.post(
                "/vault/sign",
                headers=trusted,
                json={
                    "revision": revision,
                    "person": 0,
                    "minute": 4,
                    "amount": "1",
                    "recipient": "Ada",
                    **illegal,
                },
            )
            assert response.status_code == 422 and json.dumps(illegal) not in response.text
        assert (
            client.post(
                "/vault/registration", headers=trusted, json={"revision": revision}
            ).status_code
            == 403
        )
