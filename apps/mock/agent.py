"""Deterministic agent that spends only within a mock allowance."""

from dataclasses import dataclass
from decimal import Decimal

from fastapi import HTTPException
from noha import protocol as p
from noha.allowance import Transfer

from .wallet import Wallet


@dataclass
class Agent:
    spent: Decimal = Decimal(0)
    revoked: bool = False

    def request(self, wallet: Wallet, ts: int, order: p.AgentRequest) -> p.AgentRequest | None:
        if self.revoked or order.merchant not in wallet.allowlist or order.asset != "XLM":
            raise HTTPException(403, "Agent or merchant outside the active policy.")
        payment = Transfer(order.merchant, Decimal(order.amount))
        if not payment.amount.is_finite() or payment.amount <= 0:
            raise HTTPException(422, "Choose a positive amount.")
        wallet.check(payment, ts)
        if self.spent + payment.amount > Decimal(wallet.snapshot(ts, None).agentBudget):
            return order
        wallet.pay(order.id, payment, ts, agent=True)
        self.spent += payment.amount
        return None
