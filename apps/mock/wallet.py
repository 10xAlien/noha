"""Decimal accounting for a single disposable, in-memory rehearsal."""

from decimal import Decimal

from fastapi import HTTPException
from noha import protocol as p
from noha.allowance import CAP, CONTACTS, DAY_MS, Transfer, add_merchant, allow_payment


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
        allow_payment(transfer, self.balances["XLM"], self.spent)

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
        add_merchant(self.allowlist, name)
