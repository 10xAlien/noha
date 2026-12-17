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


def test_replacement_requires_current_unlock_through_enrollment(vault, clock, monkeypatch):
    def replace():
        return vault.change("enroll", p.DayOne(revision=vault.revision, person=46))

    with pytest.raises(HTTPException, match="Unlock the current vault"):
        replace()
    opened = unlock(vault)
    original = vault.active.model_dump_json()
    clock.ms += 90_001
    with pytest.raises(HTTPException, match="Unlock the current vault"):
        replace()
    assert vault.active.model_dump_json() == original

    unlock(vault)
    original = vault.active.model_dump_json()
    enroll = vault.readings.enroll

    def slow(*args):
        credential = enroll(*args)
        clock.ms += 90_001
        return credential

    with monkeypatch.context() as ctx:
        ctx.setattr(vault.readings, "enroll", slow)
        with pytest.raises(HTTPException, match="unlock window expired"):
            replace()
    assert vault.active.model_dump_json() == original
    assert vault.snapshot().unlockedUntil is None
    unlock(vault)
    vault.network_busy = lambda: True
    with pytest.raises(HTTPException, match="current testnet review"):
        replace()
    vault.network_busy = lambda: False
    changed = replace()
    assert changed.account.credentialId != opened.account.credentialId
    assert changed.unlockedUntil is None and changed.lastProof is None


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


def stellar_order(vault):
    from stellar_sdk import StrKey

    snap = vault.snapshot()
    return p.TestnetPayment(
        revision=vault.revision,
        network="testnet",
        session="ab" * 16,
        commitment=snap.account.credentialId,
        action="heartbeat-and-pay",
        amount="1.00",
        wallet=StrKey.encode_contract(bytes([1]) * 32),
        payer=StrKey.encode_ed25519_public_key(bytes([2]) * 32),
        heartbeat=4,
        minute=5,
    )


@pytest.mark.parametrize("custom", [False, True])
def test_testnet_review_rebuilds_each_digest_and_consumes_unlock(vault, custom):
    from hashlib import sha256

    from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
    from noha.intent import testnet_digest
    from noha.vault.signing import CONTEXT
    from stellar_sdk import StrKey

    unlock(vault)
    payment = stellar_order(vault)
    with pytest.raises(HTTPException, match="offline"):
        vault.check_review(payment)
    vault.testnet = True
    if custom:
        payment = payment.model_copy(
            update={
                "amount": "0.25",
                "recipient": StrKey.encode_ed25519_public_key(bytes([3]) * 32),
            }
        )
    for changes in (
        {"minute": 4},
        {"revision": "ba" * 16},
        {"commitment": "ab" * 32},
        {"heartbeat": 1},
    ):
        with pytest.raises(HTTPException):
            vault.check_review(payment.model_copy(update=changes))
    with pytest.raises(ValueError):
        vault.network_proof(payment, 0, 12, 42, "ff" * 32)
    for rule in (0, 1):
        digest = testnet_digest(
            payment.wallet,
            payment.payer,
            rule,
            -123 - rule,
            42,
            amount=payment.amount,
            recipient=payment.recipient,
        )
        if custom and rule == 1:
            for changes in ({"amount": "0.24"}, {"recipient": None}):
                with pytest.raises(ValueError, match="changed"):
                    vault.network_proof(
                        payment.model_copy(update=changes), rule, -123 - rule, 42, digest.hex()
                    )
        raw = bytes.fromhex(vault.network_proof(payment, rule, -123 - rule, 42, digest.hex()))
        assert sha256(raw[:1312]).hexdigest() == payment.commitment
        MLDSA44PublicKey.from_public_bytes(raw[:1312]).verify(raw[1312:], digest, CONTEXT)
    with pytest.raises(HTTPException):
        vault.check_review(payment)
    assert vault.snapshot().unlockedUntil is None and vault.snapshot().account.history == []


def test_soroban_review_bounded_amount_origin_and_fields(vault, tmp_path, monkeypatch):
    from noha.testnet import Challenge
    from pydantic import ValidationError

    unlock(vault)
    order = stellar_order(vault)
    for change in (
        {"amount": "1.01"},
        {"network": "mainnet"},
        {"recipient": order.wallet},
        {"amount": "0.00"},
        {"amount": "0.1"},
        {"amount": "0.500"},
        {"digest": "ff" * 32},
        {"minute": True},
    ):
        with pytest.raises(ValidationError):
            p.TestnetPayment.model_validate(order.model_dump() | change)
    req = Challenge(
        kind="authorize",
        wallet=order.wallet,
        payer=order.payer,
        nonce="-9017199254740999",
        rule=0,
        ledger=20,
        expires=32,
        digest="ab" * 32,
    )
    req.check(order, None)
    for change in (
        {"rule": 1},
        {"expires": 33},
        {"payer": order.wallet},
        {"wallet": order.payer},
    ):
        with pytest.raises(ValueError):
            req.model_copy(update=change).check(order, None)
    with pytest.raises(ValueError):
        req.model_copy(update={"rule": 1}).check(order, req)
    req.model_copy(update={"rule": 1, "nonce": "123"}).check(order, req)
    monkeypatch.setenv("NOHA_RECORDINGS", str(tmp_path))
    monkeypatch.setenv("NOHA_TRIAL", "1")
    monkeypatch.delenv("NOHA_VAULT_DIR", raising=False)
    headers = {"Origin": "http://localhost:3000", "X-Noha-Vault": "1"}
    for flag in ("0", "1"):
        monkeypatch.setenv("NOHA_TESTNET", flag)
        with TestClient(replay.create_app(), base_url="http://localhost") as client:
            assert client.get("/vault/testnet").status_code == 403
            assert client.get("/vault/testnet", headers=headers).status_code == (
                200 if flag == "1" else 404
            )
            if flag == "1":
                assert (
                    client.post(
                        "/vault/testnet/create", headers=headers, json=order.model_dump()
                    ).status_code
                    == 422
                )
                assert (
                    client.post(
                        "/vault/testnet/pay", headers=headers, json=order.model_dump()
                    ).status_code
                    == 409
                )


def test_concurrent_testnet_review_and_stale_commitment(vault, tmp_path, clock):
    import asyncio

    from noha.testnet import Testnet

    unlock(vault)
    vault.testnet = True
    payment = stellar_order(vault)
    session = Testnet(vault, tmp_path)

    async def run():
        session.state.phase = "funded"
        session.state.session = payment.session
        session.state.payer = payment.payer
        session.state.wallet = payment.wallet
        session.state.commitment = payment.commitment
        session.approval = asyncio.get_running_loop().create_future()
        for changes in (
            {"wallet": payment.payer},
            {"amount": "0.99"},
            {"recipient": payment.payer},
            {"recipient": "G" + "A" * 55},
        ):
            with pytest.raises(HTTPException):
                await session.pay(payment.model_copy(update=changes))
        results = await asyncio.gather(
            session.pay(payment), session.pay(payment), return_exceptions=True
        )
        assert sum(isinstance(r, HTTPException) for r in results) == 1
        assert session.approval.result() == payment
        assert session.state.phase == "signing"

    asyncio.run(run())
    vault.change("lock", p.VaultChange(revision=vault.revision))
    with pytest.raises(HTTPException):
        vault.check_review(payment)


def test_portable_archive_requires_code_empty_target_and_new_reading(vault, tmp_path, clock):
    from noha.replay_vault import ClearVault, ImportKit
    from noha.vault.session_store import SessionStoreError

    with pytest.raises(HTTPException):
        vault.export(p.VaultChange(revision=vault.revision))
    first = unlock(vault)
    kit = vault.export(p.VaultChange(revision=vault.revision))
    assert set(kit) == {"archive", "code"}
    assert kit["code"] not in kit["archive"]
    with pytest.raises(HTTPException):
        vault.change("import", ImportKit(revision=vault.revision, **kit))
    keys = MemoryKeyStore()
    path = tmp_path / "new"
    other = ReplayVault(Vectors(), tmp_path, SessionStore(path, keys), clock)
    for changes in ({"code": "0" * 64}, {"archive": kit["archive"][:-12] + "A" * 12}):
        with pytest.raises(HTTPException) as err:
            other.change("import", ImportKit(revision=other.revision, **(kit | changes)))
        assert err.value.status_code == 422
        assert other.active is None
    restored = other.change("import", ImportKit(revision=other.revision, **kit))
    assert restored.account.credentialId == first.account.credentialId
    assert other.active.device != vault.active.device
    assert other.active.backup != vault.active.backup
    assert restored.unlockedUntil is None
    assert not restored.usedMinutes
    with pytest.raises(HTTPException):
        other.change("sign", order(other))
    with pytest.raises(HTTPException):
        unlock(other, person=47)
    unlock(other)
    paid = other.change("sign", order(other))
    assert other.receipt(paid.lastProof.id).verify(first.account.credentialId) == paid.lastProof
    stale = SessionStore(path, keys)
    assert stale.load()
    unlock(other)
    with pytest.raises(SessionStoreError) as caught:
        stale.erase()
    assert "vault changed" in str(caught.value)

    def clear():
        return other.change(
            "erase",
            ClearVault(
                revision=other.revision, commitment=first.account.credentialId, confirm="DELETE"
            ),
        )

    other.network_busy = lambda: True
    with pytest.raises(HTTPException):
        clear()
    other.network_busy = lambda: False
    assert clear().owner is None
    assert not list(path.glob("*.vault"))
    assert SessionStore(path, keys).load() is None
    assert kit["code"] not in other.journal.read_text()


def test_agent_review_and_revocation(vault):
    from noha.replay_vault import AgentOrder

    def order_for(merchant):
        return AgentOrder(
            revision=vault.revision,
            amount="72.50",
            merchant=merchant,
            reason="Flight reschedule",
        )

    unlock(vault)
    vault.change(
        "deny", p.DenyOrder(revision=vault.revision, requestId=vault.active.pending.id)
    )
    with pytest.raises(HTTPException) as refused:
        vault.change("request", order_for("Other"))
    assert refused.value.status_code == 403
    pending = vault.change("request", order_for("Northwind Air"))
    assert pending.request.amount == "72.50"
    revoked = vault.change("revoke", p.VaultChange(revision=vault.revision))
    assert revoked.request is None
    assert "agent-revoked" in revoked.account.rules
    assert revoked.account.spentToday == "0.00"
    with pytest.raises(HTTPException):
        vault.change("request", order_for("Northwind Air"))


def test_paired_freeze_stops_spending_and_cancels_old_orders(vault):
    vault.guarded = vault.headset = True
    unlock(vault)
    frozen = vault.change("freeze", p.VaultChange(revision=vault.revision))
    assert not frozen.request and not frozen.unlockedUntil
    assert "frozen" in frozen.account.rules
    assert frozen.account.history[0].kind == "refused"
    with pytest.raises(HTTPException) as denied:
        vault.change("resume", p.VaultChange(revision=vault.revision))
    assert denied.value.status_code == 403
    unlock(vault)
    with pytest.raises(HTTPException, match="frozen"):
        vault.change("sign", order(vault))
    assert vault.snapshot().account.balances["XLM"] == "500.00"
    resumed = vault.change("resume", p.VaultChange(revision=vault.revision))
    assert "frozen" not in resumed.account.rules
    assert not resumed.request
    assert "| freeze | 86.00 |" in vault.journal.read_text()


@pytest.mark.parametrize("sleep", ["drowsy", "asleep"])
def test_recurring_presence_needs_current_awake_unlock(vault, tmp_path, clock, sleep):
    import asyncio

    from noha.testnet import Testnet

    unlock(vault)
    vault.testnet = True
    payment = stellar_order(vault)
    session = Testnet(vault, tmp_path)
    session.state.phase = "funded"
    session.state.session = payment.session
    session.state.payer = payment.payer
    session.state.wallet = payment.wallet
    session.state.commitment = payment.commitment
    assert session.renewal() is None
    session.automatic = True

    async def tick():
        loop = asyncio.get_running_loop()
        session.approval = loop.create_future()
        start = loop.time()
        first, command = await session.next_review(start + 1)
        assert command == "renew" and first.heartbeat == payment.heartbeat
        assert start + 30 <= session.due <= loop.time() + 30
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(session.next_review(start + 1), timeout=0.01)

    asyncio.run(tick())
    vault.set_alertness(p.Alertness(state=sleep))
    assert session.renewal() is None
    with pytest.raises(HTTPException):
        unlock(vault)
    with pytest.raises(HTTPException):
        vault.change("sign", order(vault))
    vault.set_alertness(p.Alertness(state="awake"))
    assert session.renewal() is None
    unlock(vault)
    assert session.renewal()
    clock.ms += 90_001
    assert session.renewal() is None


def test_simulated_challenge_is_fresh_and_failure_keeps_vault_locked(vault, monkeypatch):
    from noha import blink_replay

    seen = []

    def response(cue, *, subject):
        assert subject == 1 and len(cue.pattern) == 3
        seen.append(cue)
        return p.Result(id=cue.id, passed=len(seen) == 2, simulated=True)

    vault.simulated_blink = True
    monkeypatch.setattr(blink_replay, "simulated_response", response)
    with pytest.raises(HTTPException):
        unlock(vault)
    assert vault.snapshot().unlockedUntil is None
    assert unlock(vault).unlockedUntil
    assert seen[0].intent != seen[1].intent and seen[0].id != seen[1].id
