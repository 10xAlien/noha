"""The public Markdown ledger must cover every archived transaction exactly once."""

import re
from unittest.mock import patch

import pytest

from scripts import transactions as log


def test_public_markdown_matches_all_receipts():
    report = log.render()
    assert log.OUT.read_text() == report
    hashes = re.findall(r"/testnet/tx/([0-9a-f]{64})", report)
    assert len(hashes) == len(set(hashes)) == 39
    assert report.count("| FAILED |") == 4
    assert report.count("| SUCCESS |") == 35
    assert report.count("Friendbot creates payer") == 6
    console = log.read("console")
    envelopes = set(console["envelopes"])
    assert envelopes == {receipt["hash"] for receipt in console["receipts"].values()}
    assert envelopes <= set(hashes)
    assert console["wallet"] in report and console["payer"] in report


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
