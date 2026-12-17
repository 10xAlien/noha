"""The public Markdown ledger must cover every archived transaction exactly once."""

import re
from unittest.mock import patch

import pytest

from scripts import transactions as log


def test_public_markdown_matches_all_receipts():
    report = log.render()
    assert log.OUT.read_text() == report
    hashes = re.findall(r"/testnet/tx/([0-9a-f]{64})", report)
    assert len(hashes) == len(set(hashes)) == 58
    assert report.count("| FAILED |") == 4
    assert report.count("| SUCCESS |") == 54
    assert report.count("Friendbot creates payer") == 9
    for name in ("console", "muse-console", "muse-v4-console"):
        console = log.read(name)
        envelopes = set(console["envelopes"])
        assert envelopes == {receipt["hash"] for receipt in console["receipts"].values()}
        assert envelopes <= set(hashes)
        assert console["wallet"] in report and console["payer"] in report
    guarded = log.read("guarded")
    assert guarded["wallet"] in report and guarded["payer"] in report
    assert guarded["receipts"]["revoke"]["hash"] in hashes
    assert guarded["revocationProbe"]["operationHash"] not in hashes
    assert "Wallet returns 0.10 test XLM to payer" in report
    assert "Wallet returns 0.25 test XLM to payer" in report


def test_missing_or_duplicate_receipt_cannot_pass():
    original = log.read
    changed = original("eeg")

    def altered(name):
        return changed if name == "eeg" else original(name)

    with patch.object(log, "read", altered):
        changed["receipts"]["payment"] = changed["receipts"]["heartbeat"]
        with pytest.raises(ValueError, match="Duplicate"):
            log.render()
        del changed["receipts"]["payment"]
        with pytest.raises(ValueError, match="Missing"):
            log.render()


def test_unlisted_funded_account_cannot_be_lost():
    original = log.read
    infrastructure = original("infrastructure")
    infrastructure["payers"]["unlisted"] = {}

    def altered(name):
        return infrastructure if name == "infrastructure" else original(name)

    with (
        patch.object(log, "read", altered),
        pytest.raises(ValueError, match="Missing archived payer"),
    ):
        log.render()
