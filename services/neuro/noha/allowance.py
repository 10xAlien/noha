"""Shared amount, time and recipient rules for local wallets."""

import re
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256

from fastapi import HTTPException
from stellar_sdk import StrKey

from . import protocol as p

DAY_MS = 86_400_000
WINDOW_SECONDS = 90
CAP = Decimal("200.00")
CONTACTS = [
    p.Contact(
        name=name,
        address=StrKey.encode_ed25519_public_key(sha256(f"mock:{name}".encode()).digest()),
    )
    for name in ("Ada", "Leo", "Orbit Books")
]


def fresh(last: int | None, ts: int) -> bool:
    return last is not None and 0 <= ts - last <= WINDOW_SECONDS * 1000


@dataclass
class Transfer:
    party: str
    amount: Decimal
    approved: bool = False

    @classmethod
    def parse(cls, body: p.Intent) -> "Transfer":
        params = body.params
        if body.kind != "transfer" or params.keys() - {"asset", "amount", "recipient"}:
            raise HTTPException(422, "Expected a local transfer")
        if params.get("asset", "XLM") != "XLM":
            raise HTTPException(422, "This account sends XLM")
        recipient = params.get("recipient", "")
        if recipient not in {item.name for item in CONTACTS} and (
            len(recipient) != 56 or not StrKey.is_valid_ed25519_public_key(recipient)
        ):
            raise HTTPException(422, "Select a contact or enter a valid Stellar address")
        amount = params.get("amount", "")
        if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,7})?", amount) or Decimal(amount) <= 0:
            raise HTTPException(422, "Use a positive amount with up to seven decimals")
        return cls(recipient, Decimal(amount))


def allow_payment(payment: Transfer, balance: str, spent: Decimal) -> None:
    if payment.amount > Decimal(balance):
        raise HTTPException(409, "Insufficient XLM")
    if spent + payment.amount > CAP:
        raise HTTPException(409, "Over today's limit")


def add_merchant(allowlist: list[str], name: str) -> None:
    name = name.strip()
    if not name or not name.isprintable():
        raise HTTPException(422, "Use a merchant name")
    if name.casefold() in {item.casefold() for item in allowlist}:
        raise HTTPException(409, "Merchant already on the allowlist")
    if len(allowlist) >= 32:
        raise HTTPException(409, "Allowlist full")
    allowlist.append(name)
