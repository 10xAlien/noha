from typing import get_args

import pytest
from noha import protocol as p

from . import fixtures
from .testnet import receipt


@pytest.mark.parametrize("scenario", get_args(p.Scenario))
def test_receipt_requires_confirmed_ledger_result(scenario):
    control = fixtures.run(scenario, "local")
    assert control.status == "blocked"
    data = (
        '{"scenario":"' + scenario + '","hash":"' + "1" * 64 + '","status":"FAILED"}'
    ).encode()
    result = receipt(control.model_copy(), data, True)
    assert result.status == "blocked" and result.hash == "1" * 64
    assert receipt(control.model_copy(), data, False).status == "error"
    assert (
        receipt(control.model_copy(), data.replace(b"FAILED", b"SUBMITTING"), True).status
        == "error"
    )
    assert (
        receipt(control.model_copy(), data.replace(b"FAILED", b"SUCCESS"), True).status
        == "accepted"
    )
    assert receipt(control.model_copy(), b"invalid", True).hash is None
