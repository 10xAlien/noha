"""Independent Guarded V2 Wasm checks for a reviewed offline replay instruction."""

import argparse
import os
import struct
import subprocess
from base64 import b64encode
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pydantic import Field
from stellar_sdk import Address, Asset, StrKey, scval, xdr
from webauthn.helpers import (
    decode_credential_public_key,
    decoded_public_key_to_cryptography,
    parse_authentication_credential_json,
)
from webauthn.helpers.exceptions import WebAuthnException

from scripts.browser_proof import encode

from . import protocol as p
from .allowance import DAY_MS, WINDOW_SECONDS
from .boundary import public_frame
from .intent import authorization_digest
from .loopback import ORIGIN
from .receipt import Instruction, Receipt
from .vault.signing import CONTEXT, Signature

if TYPE_CHECKING:
    from .replay_vault import ReplayVault, Stored

ROOT = Path(__file__).resolve().parents[3]
HOST = ROOT / "contracts/target/debug/examples/agent"
LOG = ROOT / ".cache/guarded"
UNIT = 10_000_000
DAILY = 200 * UNIT
EVERYDAY = 100 * UNIT
AGENT = 50 * UNIT
PASSKEY_ORIGIN = "http://localhost:3000"
WALLET = Address(StrKey.encode_contract(bytes([4]) * 32))
EXPIRY = 1100


class GuardedError(Exception):
    """The optional local contract check could not verify this instruction."""


def _units(value: str) -> int:
    amount = Decimal(value) * UNIT
    if not amount.is_finite() or not 0 <= amount <= 500 * UNIT or int(amount) != amount:
        raise ValueError("Invalid XLM balance")
    return int(amount)


class Opening(p.Wire):
    """Exact initial balances of a disposable ledger in stroops."""

    balance: int = Field(ge=0, le=500 * UNIT)
    spent: int = Field(ge=0, le=DAILY)
    delegated: int = Field(ge=0, le=DAILY)
    day: int = Field(ge=0, le=2**32 - 1)

    @classmethod
    def from_wallet(cls, wallet: p.Account, day: int) -> "Opening":
        if (
            wallet.mode != "replay"
            or wallet.address is not None
            or _units(wallet.dailyCap) != DAILY
            or _units(wallet.agentBudget) != AGENT
        ):
            raise ValueError("Unexpected Guarded account policy")
        return cls(
            balance=_units(wallet.balances["XLM"]),
            spent=_units(wallet.spentToday),
            delegated=sum(
                _units(row.amount)
                for row in wallet.history
                if row.kind == "agent" and row.at // DAY_MS == day
            ),
            day=day,
        )

    def digest(self) -> str:
        return sha256(
            b"noha/guarded/opening/v1\0"
            + struct.pack(">QQQI", self.balance, self.spent, self.delegated, self.day)
        ).hexdigest()

    def check(self, order: Instruction) -> None:
        amount = order.stroops
        if (
            self.digest() != order.guarded
            or order.at // DAY_MS != self.day
            or self.delegated > self.spent
            or self.spent + self.balance > 500 * UNIT
            or not amount
            or amount > self.balance
            or amount + self.spent > DAILY
            or (order.factor is not None) != (amount + self.spent > EVERYDAY)
            or (order.kind == "agent" and amount <= AGENT)
        ):
            raise ValueError("Invalid Guarded payment or opening state")


def snapshot(wallet: p.Account, day: int) -> str:
    """Include the opening state in every signed instruction and WebAuthn challenge."""
    return Opening.from_wallet(wallet, day).digest()


def destination(order: Instruction) -> str:
    name = order.recipient
    if not order.guarded or not name or order.kind not in ("transfer", "agent"):
        raise ValueError("Expected a Guarded payment")
    if StrKey.is_valid_ed25519_public_key(name):
        return name
    if order.kind == "agent" and name.isprintable() and len(name) <= 64:
        return StrKey.encode_ed25519_public_key(
            sha256(b"noha/merchant/v1\0" + name.encode()).digest()
        )
    raise ValueError("Expected a Stellar recipient")


def _rule(order: Instruction) -> int:
    return 4 if order.kind == "agent" else 2 if order.factor else 1


def _digest(order: Instruction, *, pulse: bool) -> bytes:
    # A per-instruction network prevents transplanting authorizations between isolated runs.
    network = "Noha local Guarded V2: " + order.digest().hex()
    recipient = destination(order)
    if not order.stroops or order.stroops > DAILY:
        raise ValueError("Unexpected amount")
    if pulse:
        call = xdr.InvokeContractArgs(
            WALLET.to_xdr_sc_address(), xdr.SCSymbol(b"heartbeat"), []
        )
    else:
        token = Address(Asset.native().contract_id(network))
        call = xdr.InvokeContractArgs(
            token.to_xdr_sc_address(),
            xdr.SCSymbol(b"transfer"),
            [
                scval.to_address(WALLET),
                scval.to_address(recipient),
                scval.to_int128(order.stroops),
            ],
        )
    return authorization_digest(
        sha256(network.encode()).digest(),
        WALLET,
        call,
        0 if pulse else _rule(order),
        103 if pulse else 104,
        EXPIRY,
    )


def challenge(order: Instruction) -> bytes:
    """ML-DSA and the optional localhost passkey sign this same contract authorization."""
    return _digest(order, pulse=False)


def _owner(payment: Receipt) -> bytes:
    if payment.passkey is None:
        return b""
    if ORIGIN != PASSKEY_ORIGIN:
        raise ValueError("Guarded requires localhost:3000 for passkey reviews")
    key = decoded_public_key_to_cryptography(
        decode_credential_public_key(bytes.fromhex(payment.passkey.publicKey))
    )
    response = parse_authentication_credential_json(payment.passkey.response).response
    values = {
        "publicKey": key.public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo),
        "authenticatorData": response.authenticator_data,
        "signature": response.signature,
        "clientData": response.client_data_json,
    }
    return (104).to_bytes(8, "big") + encode(
        {k: b64encode(v).decode() for k, v in values.items()}, challenge(payment.instruction)
    )


class ContractReceipt(p.Wire):
    """Public proofs only. Pin the enrollment commitment before trusting an archive."""

    opening: Opening
    unlock: Receipt
    payment: Receipt
    heartbeatSignature: str = Field(pattern="^[a-f0-9]{4840}$")
    transferSignature: str = Field(pattern="^[a-f0-9]{4840}$")
    ageMs: int = Field(ge=0, le=WINDOW_SECONDS * 1000)

    def frame(self, commitment: str) -> bytes:
        unlock = self.unlock.verify(commitment)
        self.payment.verify(commitment)
        order = self.payment.instruction
        self.opening.check(order)
        if (
            unlock.kind != "unlock"
            or unlock.id != order.unlock
            or order.minute == unlock.minute
            or order.expires != unlock.at + WINDOW_SECONDS * 1000
            or order.at < unlock.at
            or unlock.at + self.ageMs < order.at
            or (unlock.at + self.ageMs) // DAY_MS != self.opening.day
            or not order.stroops
        ):
            raise ValueError("Invalid unlock or payment window")
        key = bytes.fromhex(self.payment.publicKey)
        public = MLDSA44PublicKey.from_public_bytes(key)
        beat = Signature(key, bytes.fromhex(self.heartbeatSignature))
        send = Signature(key, bytes.fromhex(self.transferSignature))
        public.verify(beat.signature, _digest(order, pulse=True), CONTEXT)
        public.verify(send.signature, challenge(order), CONTEXT)
        return (
            public_frame(bytes.fromhex(commitment), beat, send)
            + order.digest()
            + StrKey.decode_ed25519_public_key(destination(order))
            + struct.pack(
                ">QQQQIB",
                self.opening.balance,
                self.opening.spent,
                self.opening.delegated,
                order.stroops,
                self.ageMs // 1000,
                _rule(order),
            )
            + _owner(self.payment)
        )

    def transcript(self) -> list[str]:
        before = self.opening
        order = self.payment.instruction
        value = order.stroops
        if not value:
            raise ValueError("Missing payment amount")
        return [
            f"fund {before.balance} {before.spent} {before.delegated}",
            "missing_heartbeat denied",
            "heartbeat verified",
            "expired_91s denied",
            f"amount_edit {2 if value == 1 else value - 1} denied",
            f"transfer {_rule(order)} {value} {before.balance - value} {before.spent + value}",
            "repeat denied",
            "verified",
        ]


def _append(digest: str, result: str) -> None:
    LOG.mkdir(mode=0o700, parents=True, exist_ok=True)
    when = datetime.now(UTC).isoformat(timespec="milliseconds")
    with (LOG / "local.md").open("a", encoding="utf-8") as out:
        if out.tell() == 0:
            out.write(
                "# Local Guarded V2 checks\n\n"
                "Isolated Soroban ledgers. No network submissions. Values in stroops. "
                "Funding shows wallet balance, prior daily spend and prior agent spend. "
                "Transfers show rule, amount, resulting wallet balance and daily spend. "
                "Each recipient starts with a 10 XLM fixture reserve.\n\n"
                "| UTC | Instruction digest | Host action |\n| --- | --- | --- |\n"
            )
        out.write(f"| {when} | {digest} | {result} |\n")


def run_host(proof: ContractReceipt, commitment: str, *, replay: bool = False) -> None:
    """Rebuild the native-XLM calls, reject partial runs and retain local evidence."""
    frame = proof.frame(commitment)
    digest = proof.payment.digest
    _append(digest, "Recheck started" if replay else "Check started")
    try:
        run = subprocess.run(
            [HOST, "--wallet"], input=frame, capture_output=True, timeout=25, check=False
        )
    except (OSError, subprocess.SubprocessError):
        _append(digest, "Host unavailable or interrupted · unverified")
        raise
    actual = run.stdout.splitlines()
    expected = proof.transcript()
    for output, row in zip(actual, expected):
        if output != row.encode():
            if output == b"transfer denied":
                _append(digest, "Transfer denied")
            break
        _append(digest, row)
    if run.returncode or actual != [row.encode() for row in expected]:
        _append(digest, "Host check failed · unverified")
        raise GuardedError
    if not replay:
        path = LOG / f"{digest}.json"
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
            out.write(proof.model_dump_json(indent=2) + "\n")


def verify_payment(
    vault: "ReplayVault", record: "Stored", order: Instruction, person: int
) -> None:
    """Called with the vault locked and the engine's local receipt already verified."""
    beat = vault.heartbeat
    first = vault.guarded_unlock_person
    if (
        not vault.guarded
        or vault.testnet
        or (order.factor is not None and ORIGIN != PASSKEY_ORIGIN)
        or beat is None
        or first is None
        or beat.id != order.unlock
        or (
            order.kind == "agent"
            and (
                "agent-revoked" in record.wallet.rules
                or not record.pending
                or order.order != record.pending.id
                or record.pending.merchant not in record.wallet.allowlist
            )
        )
    ):
        raise GuardedError
    try:
        start = Opening.from_wallet(record.wallet, record.day)
        start.check(order)
        if order.expires is None or not order.at <= vault.clock() <= order.expires:
            raise GuardedError
        pulse = vault.readings.sign(
            record.credential, record.device, first, beat.minute, _digest(order, pulse=True)
        )
        send = vault.readings.sign(
            record.credential, record.device, person, order.minute, challenge(order)
        )
        if (
            pulse.commitment != record.credential.commitment
            or pulse.public_key != send.public_key
        ):
            raise GuardedError
        proof = ContractReceipt(
            opening=start,
            unlock=record.receipts[beat.id],
            payment=record.receipts[order.digest().hex()],
            heartbeatSignature=pulse.signature.hex(),
            transferSignature=send.signature.hex(),
            ageMs=vault.clock() - beat.at,
        )
        run_host(proof, record.wallet.credentialId)
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        InvalidSignature,
        WebAuthnException,
        ArithmeticError,
        TypeError,
    ):
        raise GuardedError from None


def recheck(receipt: Receipt) -> dict[str, str | int | list[str]]:
    """Reproduce only a payment already retained in the current vault."""
    order = receipt.instruction
    if order.guarded is None or order.kind not in ("transfer", "agent") or not order.stroops:
        raise GuardedError
    try:
        digest = order.digest().hex()
        path = LOG / f"{digest}.json"
        if path.is_symlink() or path.stat().st_size > 128 * 1024:
            raise GuardedError
        proof = ContractReceipt.model_validate_json(path.read_bytes())
        if proof.payment != receipt:
            raise GuardedError
        run_host(proof, order.commitment, replay=True)
        return {
            "digest": digest,
            "rule": _rule(order),
            "recipient": destination(order),
            "stroops": order.stroops,
            "spentStroops": proof.opening.spent + order.stroops,
            "balanceStroops": proof.opening.balance - order.stroops,
            "ageMs": proof.ageMs,
            "checks": ["missing_heartbeat", "expired_91s", "amount_edit", "repeat"],
        }
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        InvalidSignature,
        WebAuthnException,
        ArithmeticError,
        TypeError,
    ):
        raise GuardedError from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--commitment", required=True, help="Trusted enrollment commitment")
    args = parser.parse_args()
    proof = ContractReceipt.model_validate_json(args.proof.read_bytes())
    run_host(proof, args.commitment, replay=True)
    print("Guarded V2 verified locally", proof.payment.digest)


if __name__ == "__main__":
    main()
