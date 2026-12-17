"""Guarded checks against disposable accounts. No network or local authenticator."""

import json
import os
from base64 import urlsafe_b64encode
from hashlib import sha256
from secrets import token_bytes

import numpy as np
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException
from noha import guarded_local as guard
from noha import protocol as p
from noha.allowance import CONTACTS
from noha.passkey import Passkey
from noha.receipt import Instruction
from noha.recordings import Recordings
from noha.replay_vault import ReplayVault
from noha.vault.gate import Credential
from webauthn.helpers import encode_cbor


class Synthetic(Recordings):
    def __init__(self):
        super().__init__()
        self.vector = np.random.default_rng(42).normal(size=64)
        self.reads = []

    def enroll(self, person, device):
        return Credential.enroll(np.stack([self.vector, self.vector]), device)

    def sign(self, credential, device, person, minute, digest):
        self.reads.append((person, minute, digest))
        return credential.sign(self.vector if person == 46 else -self.vector, device, digest)


def request(wallet, amount, *, person=46, minute=5, agent=False, recipient="Ada"):
    order = wallet.snapshot().request if agent else None
    return p.LocalTransfer(
        revision=wallet.revision,
        person=person,
        minute=minute,
        amount=amount,
        recipient=order.merchant if order else recipient,
        agentId=order.id if order else None,
    )


def unlock(wallet, person=46, minute=4):
    return wallet.change(
        "unlock", p.ReturnReading(revision=wallet.revision, person=person, minute=minute)
    )


@pytest.fixture
def wallet(monkeypatch):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.setattr("noha.passkey.ORIGIN", guard.PASSKEY_ORIGIN)
    monkeypatch.setattr(guard, "ORIGIN", guard.PASSKEY_ORIGIN)
    vault = ReplayVault(Synthetic(), guard.LOG / "tests", guarded=True)
    vault.change("enroll", p.DayOne(revision=vault.revision, person=46))
    unlock(vault)
    return vault


def assertion(wallet, order):
    # Generate a disposable software ES256 response with user-presence/verification flags.
    key = ec.generate_private_key(ec.SECP256R1())
    numbers = key.public_key().public_numbers()
    cose = encode_cbor(
        {
            1: 2,
            3: -7,
            -1: 1,
            -2: numbers.x.to_bytes(32, "big"),
            -3: numbers.y.to_bytes(32, "big"),
        }
    )
    credential = token_bytes(16)
    wallet.active.passkey = Passkey(credential=credential.hex(), key=cose.hex(), counter=0)
    options = json.loads(wallet.options(order))
    client = json.dumps(
        {
            "type": "webauthn.get",
            "challenge": options["challenge"],
            "origin": "http://localhost:3000",
            "crossOrigin": False,
        }
    ).encode()
    authenticator = sha256(b"localhost").digest() + b"\x05\0\0\0\1"
    signature = key.sign(authenticator + sha256(client).digest(), ec.ECDSA(hashes.SHA256()))

    def encode(raw):
        return urlsafe_b64encode(raw).decode().rstrip("=")

    return json.dumps(
        {
            "id": encode(credential),
            "rawId": encode(credential),
            "type": "public-key",
            "response": {
                "clientDataJSON": encode(client),
                "authenticatorData": encode(authenticator),
                "signature": encode(signature),
            },
        }
    )


def archived(snapshot):
    path = guard.LOG / f"{snapshot.lastProof.id}.json"
    return guard.ContractReceipt.model_validate_json(path.read_bytes())


def test_guarded_context_binds_every_value():
    before = guard.Opening(balance=500 * guard.UNIT, spent=0, delegated=0, day=0)
    order = Instruction(
        kind="transfer",
        commitment="11" * 32,
        at=10,
        minute=2,
        asset="XLM",
        stroops=2,
        recipient=CONTACTS[0].address,
        unlock="00" * 32,
        expires=90_000,
        guarded=before.digest(),
    )
    before.check(order)
    for fields in (
        {"nonce": "ab" * 32},
        {"minute": 3},
        {"recipient": CONTACTS[1].address},
        {"stroops": 3},
        {"unlock": "22" * 32},
        {"guarded": "22" * 32},
        {"factor": "33" * 32},
        {"kind": "agent", "order": "42"},
    ):
        changed = order.model_copy(update=fields)
        assert changed.challenge() != order.challenge()
    with pytest.raises(ValueError):
        before.check(order.model_copy(update={"stroops": 100 * guard.UNIT + 1}))
    with pytest.raises(ValueError):
        before.model_copy(update={"spent": 1}).check(order)
    with pytest.raises(ValueError):
        guard.destination(order.model_copy(update={"recipient": "invalid"}))


def test_bridge_failure_leaves_no_balance_change(wallet, monkeypatch, tmp_path):
    monkeypatch.setattr(guard, "HOST", tmp_path / "missing-host")
    old = wallet.snapshot()
    with pytest.raises(HTTPException, match="Guarded"):
        wallet.change("sign", request(wallet, "7.2500001"))
    current = wallet.snapshot()
    assert current.unlockedUntil is None
    assert old.account.balances == current.account.balances
    assert current.account.history == []
    assert current.lastProof == old.lastProof
    assert len(wallet.active.receipts) == 1
    assert [row[:2] for row in wallet.readings.reads] == [(46, 4), (46, 5), (46, 4), (46, 5)]


def test_testnet_and_unregistered_high_totals_stop_before_signing(wallet):
    wallet.testnet = True
    with pytest.raises(HTTPException, match="offline"):
        wallet.change("sign", request(wallet, "7"))
    wallet.testnet = False
    with pytest.raises(HTTPException, match="Register"):
        wallet.change("sign", request(wallet, "100.0000001"))
    assert len(wallet.readings.reads) == 1


def test_wrong_signer_cannot_reach_contract(wallet, monkeypatch):
    monkeypatch.setattr(guard, "run_host", lambda *a: pytest.fail("Unexpected execution"))
    with pytest.raises(HTTPException, match="did not unlock"):
        wallet.change("sign", request(wallet, "15", person=47))
    assert wallet.snapshot().unlockedUntil is None
    assert wallet.snapshot().account.balances["XLM"] == "500.00"


def test_guarded_passkey_rejects_other_origins_before_host(wallet, monkeypatch):
    monkeypatch.setattr(guard, "ORIGIN", "http://localhost:3001")
    monkeypatch.setattr(guard, "run_host", lambda *a: pytest.fail("Unexpected execution"))
    body = request(wallet, "101")
    with pytest.raises(HTTPException, match="localhost:3000"):
        assertion(wallet, body)
    with pytest.raises(HTTPException, match="localhost:3000"):
        wallet.change("sign", body)
    assert wallet.prepared is None and len(wallet.readings.reads) == 1
    assert wallet.snapshot().account.balances["XLM"] == "500.00"


host = pytest.mark.skipif(
    os.getenv("NOHA_TEST_GUARDED") != "1", reason="Build the cached local wallet host first"
)


@host
def test_running_wasm_and_two_signed_spending_snapshots(wallet):
    first = wallet.change("sign", request(wallet, "0.0000001", recipient=CONTACTS[1].address))
    assert first.account.balances["XLM"] == "499.9999999"
    saved = archived(first)
    assert saved.payment.instruction.recipient == CONTACTS[1].address
    signer = first.account.credentialId
    controls = guard.recheck(saved.payment)
    assert controls["recipient"] == CONTACTS[1].address
    assert controls["checks"] == ["missing_heartbeat", "expired_91s", "amount_edit", "repeat"]
    assert controls["balanceStroops"] == 4_999_999_999
    assert wallet.snapshot().account.balances["XLM"] == "499.9999999"
    with pytest.raises(guard.GuardedError):
        guard.recheck(saved.unlock)
    with pytest.raises(guard.GuardedError):
        guard.recheck(saved.payment.model_copy(update={"digest": "00" * 32}))
    with pytest.raises(ValueError, match="Signer mismatch"):
        saved.frame("ab" * 32)
    with pytest.raises(InvalidSignature):
        saved.model_copy(update={"transferSignature": saved.heartbeatSignature}).frame(signer)
    with pytest.raises(ValueError, match="opening state"):
        saved.model_copy(
            update={"opening": saved.opening.model_copy(update={"balance": 4})}
        ).frame(signer)
    second = wallet.change("sign", request(wallet, "86.00", minute=3, agent=True))
    receipt = archived(second)
    assert receipt.payment.instruction.kind == "agent"
    assert receipt.opening.spent == 1
    assert second.account.balances["XLM"] == "413.9999999"
    assert second.request is None
    with pytest.raises(HTTPException, match="Register"):
        wallet.change("sign", request(wallet, "14", minute=1))


@host
@pytest.mark.parametrize("agent", [False, True])
def test_verified_passkey_crosses_cumulative_threshold(wallet, agent):
    first = wallet.change("sign", request(wallet, "50.00"))
    assert first.account.balances["XLM"] == "450.00"
    body = request(wallet, "86.00", minute=3, agent=agent)
    response = assertion(wallet, body)
    paid = wallet.change("sign", body.model_copy(update={"assertion": response}))
    assert paid.account.balances["XLM"] == "364.00"
    assert paid.lastProof.passkey
    assert archived(paid).opening.spent == 50 * guard.UNIT
    with pytest.raises(HTTPException, match="limit"):
        wallet.change("sign", request(wallet, "64.0000001", minute=1))


@pytest.mark.slow
@pytest.mark.skipif(
    os.getenv("NOHA_TEST_GUARDED_MUSE") != "1", reason="Requires locally cached UNIVERSE files"
)
def test_muse_field_signs_guarded_wasm(monkeypatch):
    from noha.muse_recordings import MuseRecordings

    monkeypatch.setenv("NOHA_MUSE", "1")
    monkeypatch.setenv("NOHA_MUSE_V6", "1")
    monkeypatch.setenv("NOHA_TESTNET", "0")
    monkeypatch.setenv("NOHA_OFFLINE", "1")
    vault = ReplayVault(MuseRecordings(), guard.LOG / "muse")
    vault.guarded = True
    enrolled = vault.change("enroll", p.DayOne(revision=vault.revision, person=117))
    with pytest.raises(HTTPException, match="did not unlock"):
        unlock(vault, 101, 1)
    unlock(vault, 117, 1)
    paid = vault.change(
        "sign", request(vault, "12.3456789", person=117, minute=2, recipient="Leo")
    )
    proof = archived(paid)
    assert paid.account.balances["XLM"] == "487.6543211"
    assert proof.payment.instruction.recipient == CONTACTS[1].address
    guard.run_host(proof, enrolled.account.credentialId, replay=True)
