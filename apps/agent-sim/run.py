"""Use only the isolated mock account. The Guarded contract has separate ledger tests."""

from fastapi import HTTPException
from noha.protocol import AgentRequest

from apps.mock.agent import Agent
from apps.mock.wallet import Wallet

wallet = Wallet(0, empty=False)
agent = Agent()
for i, amount in enumerate(("12.00", "38.00", "86.00", "1.00")):
    order = AgentRequest(
        id=f"order-{i}", merchant="Northwind Air", amount=amount, asset="XLM", reason="Seat"
    )
    try:
        pending = agent.request(wallet, i, order)
        action = "Needs owner approval" if pending else "Paid within budget"
    except HTTPException as error:
        action = str(error.detail)
    print(f"MOCK · {amount} XLM · {action} · {wallet.balances['XLM']} XLM remaining")
    if i == 2:
        agent.revoked = True
