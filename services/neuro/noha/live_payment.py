"""Local headset instructions and independently verifiable ML-DSA receipts."""

import json
from decimal import Decimal
from hashlib import sha256
from secrets import token_hex
from time import time_ns
from typing import Literal

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from fastapi import HTTPException
from pydantic import Field
from stellar_sdk import StrKey

from . import protocol as p
from .allowance import CONTACTS, Transfer
from .live import LiveError
from .vault.signing import CONTEXT, Signature

SESSION_STROOPS = 100 * 10_000_000
DOMAIN = b"noha/local-headset-transfer/v2\0"


def address(party: str) -> str:
    return next((c.address for c in CONTACTS if c.name == party), party)


class Payment(p.Wire):
    recipient: str = Field(min_length=1, max_length=56)
    amount: str = Field(pattern=r"^[0-9]{1,3}(?:\.[0-9]{1,2})?$")

    def prepare(self, commitment: str, available: int) -> "LiveInstruction":
        try:
            transfer = Transfer.parse(p.Intent(kind="transfer", params=self.model_dump()))
        except HTTPException as exc:
            raise LiveError(str(exc.detail)) from None
        stroops = int(transfer.amount * 10_000_000)
        if stroops > available:
            raise LiveError("Choose an amount within the remaining local balance.")
        return LiveInstruction(
            commitment=commitment,
            at=time_ns() // 1_000_000,
            party=transfer.party,
            recipient=address(transfer.party),
            stroops=stroops,
        )


class LiveInstruction(p.Wire):
    scope: Literal["offline-headset-v2"] = "offline-headset-v2"
    kind: Literal["transfer"] = "transfer"
    asset: Literal["XLM"] = "XLM"
    commitment: str = Field(pattern="^[a-f0-9]{64}$")
    at: p.Timestamp
    nonce: str = Field(default_factory=lambda: token_hex(32), pattern="^[a-f0-9]{64}$")
    party: str = Field(min_length=1, max_length=56)
    recipient: str = Field(pattern="^G[A-Z2-7]{55}$")
    stroops: int = Field(gt=0, le=SESSION_STROOPS, multiple_of=100_000)

    @property
    def amount(self) -> str:
        return f"{Decimal(self.stroops) / 10_000_000:.2f}"

    def digest(self) -> bytes:
        raw = json.dumps(self.model_dump(), sort_keys=True, separators=(",", ":")).encode(
            "ascii"
        )
        return sha256(DOMAIN + raw).digest()


class LiveReceipt(p.Wire):
    instruction: LiveInstruction
    digest: str = Field(pattern="^[a-f0-9]{64}$")
    publicKey: str = Field(pattern="^[a-f0-9]{2624}$")
    signature: str = Field(pattern="^[a-f0-9]{4840}$")

    @classmethod
    def issue(cls, order: LiveInstruction, proof: Signature) -> "LiveReceipt":
        receipt = cls(
            instruction=order,
            digest=order.digest().hex(),
            publicKey=proof.public_key.hex(),
            signature=proof.signature.hex(),
        )
        receipt.verify(order.commitment)
        return receipt

    def verify(self, expected: str) -> None:
        order = self.instruction
        key = bytes.fromhex(self.publicKey)
        if sha256(key).hexdigest() != expected or order.commitment != expected:
            raise ValueError("Signer mismatch")
        if not StrKey.is_valid_ed25519_public_key(
            order.recipient
        ) or order.recipient != address(order.party):
            raise ValueError("Recipient mismatch")
        digest = order.digest()
        if digest.hex() != self.digest:
            raise ValueError("Instruction mismatch")
        MLDSA44PublicKey.from_public_bytes(key).verify(
            bytes.fromhex(self.signature), digest, CONTEXT
        )
