from decimal import Decimal

import pytest
from fastapi import HTTPException

from apps.mock.agent import Agent
from apps.mock.server import AGENT
from apps.mock.wallet import Wallet


def test_agent_pays_then_escalates_and_stops():
    wallet = Wallet(0, empty=False)
    agent = Agent()
    assert not agent.request(wallet, 1, AGENT.model_copy(update={"amount": "50.00"}))
    assert agent.spent == Decimal(50)
    assert agent.request(wallet, 2, AGENT) == AGENT
    with pytest.raises(HTTPException):
        agent.request(wallet, 3, AGENT.model_copy(update={"merchant": "Other"}))
    agent.revoked = True
    with pytest.raises(HTTPException):
        agent.request(wallet, 4, AGENT)
    assert wallet.balances["XLM"] == "1190.00"
