"""Public vectors captured from packages/sdk/src/index.ts authorizeTestnet offline."""

import json
from pathlib import Path

import pytest
from noha.intent import PRESENCE, TEST_XLM
from noha.intent import testnet_digest as digest
from stellar_sdk import StrKey

WALLET = "CAAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQC526"
PAYER = "GABAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEJXA"


def test_pins_match_reviewed_deployment_and_javascript_native_asset() -> None:
    manifest = Path(__file__).resolve().parents[3] / "deployments" / "testnet-archive.json"
    data = json.loads(manifest.read_text())
    assert data["network"] == "testnet"
    assert PRESENCE == data["contracts"]["presence"]["contractId"]
    assert TEST_XLM == "CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC"


@pytest.mark.parametrize(
    "rule, nonce, expires, expected",
    [
        (
            0,
            1234567890123456789,
            6287345,
            "2dfdfb8d9262be628f0fa3e44a632cfa552b683cad6131d4136e2f2ff1b5c82f",
        ),
        (
            1,
            -1234567890123456789,
            6287351,
            "8ff1775a5f9901ea840083584e8142546894db99723a923b8babad8d06d3c30f",
        ),
        (
            0,
            -(2**63),
            2**32 - 1,
            "7e088c025e51f80ac0f399d1b12cac0a63be1d90ab5373488c9728e6df8936b5",
        ),
        (
            1,
            2**63 - 1,
            1,
            "99337f32e7b8005d41ae059794aab34347afa0d648f4ced3c0cfbd95208d0360",
        ),
    ],
)
def test_matches_js_sdk(
    rule: int, nonce: int, expires: int, expected: str, monkeypatch
) -> None:
    monkeypatch.setenv("NOHA_ARCHIVE", "1")
    assert digest(WALLET, PAYER, rule, nonce, expires) == bytes.fromhex(expected)


def test_transfer_cannot_increase_amount_by_one_stroop() -> None:
    # Same JS vector as the second example above, with a 10,000,001 stroop transfer.
    altered = bytes.fromhex("79ca6393b0676a2a9b77e3ddd2652789a210bb4b9c16d106b091942def51b637")
    assert digest(WALLET, PAYER, 1, -1234567890123456789, 6287351) != altered


@pytest.mark.parametrize("rule", [0, 1])
def test_account_nonce_expiry_and_transfer_recipient_binding(rule: int) -> None:
    original = digest(WALLET, PAYER, rule, 0, 42)
    assert original != digest(StrKey.encode_contract(bytes(32)), PAYER, rule, 0, 42)
    assert original != digest(WALLET, PAYER, rule, 1, 42)
    assert original != digest(WALLET, PAYER, rule, 0, 43)
    other = StrKey.encode_ed25519_public_key(bytes(32))
    # The heartbeat is for the wallet alone. The signer session must pin the payer too.
    assert (original == digest(WALLET, other, rule, 0, 42)) == (rule == 0)


@pytest.mark.parametrize(
    "wallet,payer",
    [
        (PAYER, PAYER),
        (WALLET, WALLET),
        (WALLET[:-1] + "A", PAYER),
        (WALLET, PAYER[:-1] + "X"),
        (WALLET, PAYER.lower()),
        (" " + WALLET, PAYER),
        (None, PAYER),
        (WALLET, b""),
    ],
)
@pytest.mark.parametrize("rule", [0, 1])
def test_bad_strkeys(wallet: str, payer: str, rule: int) -> None:
    with pytest.raises(ValueError):
        digest(wallet, payer, rule, 0, 1)


@pytest.mark.parametrize(
    "rule, nonce, expires",
    [
        (2, 0, 1),
        (-1, 0, 1),
        (True, 0, 1),
        (1.0, 0, 1),
        (0, -(2**63) - 1, 1),
        (1, 2**63, 1),
        (0, False, 1),
        (1, "123", 1),
        (0, 0, 0),
        (1, 0, 2**32),
        (1, 0, True),
        (0, 0, 1.0),
    ],
)
def test_rejects_ambiguous_or_out_of_range_numbers(rule: int, nonce: int, expires: int) -> None:
    with pytest.raises(ValueError):
        digest(WALLET, PAYER, rule, nonce, expires)
