"""Decimal accounting for a single disposable, in-memory rehearsal."""

import re
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256

from fastapi import HTTPException
from noha import protocol as p
from stellar_sdk import StrKey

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
            raise HTTPException(422, "Expected a mock transfer")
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


class Wallet:
    def __init__(self, ts: int, *, empty: bool) -> None:
        self.spent = Decimal("0.00")
        self.day = ts // DAY_MS
        self.balances = {} if empty else {"XLM": "1286.00", "USDC": "320.00"}
        self.allowlist = [] if empty else ["ShopBot", "Northwind Air"]
        self.credential_id = "mock-credential"
        self.issued_at = ts
        self.history: list[p.Activity] = []
        if not empty:
            self.record(
                "mock-funding", "received", Transfer("Test fixture", Decimal("1286.00")), ts
            )
            self.record(
                "mock-limit",
                "refused",
                Transfer("Leo", Decimal("10.00")),
                ts,
                "Heartbeat expired",
            )
            self.pay("mock-seat", Transfer("Northwind Air", Decimal("12.00")), ts, agent=True)
            self.pay("mock-shopping", Transfer("ShopBot", Decimal("9.00")), ts, agent=True)
            self.pay("mock-first", Transfer("Ada", Decimal("25.00")), ts)

    def roll_day(self, ts: int) -> None:
        if ts // DAY_MS > self.day:
            self.day = ts // DAY_MS
            self.spent = Decimal("0.00")

    def snapshot(self, ts: int, last: int | None) -> p.Account:
        self.roll_day(ts)
        return p.Account(
            mode="mock",
            address=None,
            signers=["mock-neural"],
            rules=["everyday"],
            balances=self.balances,
            lastHeartbeat=last,
            dailyCap=str(CAP),
            spentToday=str(self.spent),
            credentialId=self.credential_id,
            issuedAt=self.issued_at,
            contacts=CONTACTS,
            history=self.history,
            agentBudget="50.00",
            allowlist=self.allowlist,
        )

    def check(self, transfer: Transfer, ts: int) -> None:
        self.roll_day(ts)
        if transfer.amount > Decimal(self.balances.get("XLM", "0")):
            raise HTTPException(409, "Insufficient XLM")
        if self.spent + transfer.amount > CAP:
            raise HTTPException(409, "Over today's limit")

    def record(
        self,
        key: str,
        kind: p.ActivityKind,
        payment: Transfer,
        ts: int,
        detail: str = "Mock payment",
    ) -> None:
        self.history.insert(
            0,
            p.Activity(
                id=key,
                kind=kind,
                party=payment.party,
                asset="XLM",
                amount=str(payment.amount),
                at=ts,
                detail=detail,
            ),
        )
        del self.history[128:]

    def pay(self, key: str, transfer: Transfer, ts: int, *, agent: bool = False) -> None:
        # Recheck at settlement in case another request has consumed today's allowance.
        try:
            self.check(transfer, ts)
        except HTTPException as exc:
            self.record(key, "refused", transfer, ts, str(exc.detail))
            raise
        self.balances["XLM"] = str(Decimal(self.balances["XLM"]) - transfer.amount)
        self.spent += transfer.amount
        self.record(key, "agent" if agent else "sent", transfer, ts)

    def add_merchant(self, name: str) -> None:
        name = name.strip()
        if not name or not name.isprintable():
            raise HTTPException(422, "Use a merchant name")
        if name.casefold() in {item.casefold() for item in self.allowlist}:
            raise HTTPException(409, "Merchant already on the allowlist")
        if len(self.allowlist) >= 32:
            raise HTTPException(409, "Allowlist full")
        self.allowlist.append(name)
