"""The public Markdown ledger must cover every archived transaction exactly once."""

import re
from unittest.mock import patch

import pytest

from scripts import transactions as log


def test_public_markdown_matches_all_receipts():
    report = log.render()
    assert log.OUT.read_text() == report
    hashes = re.findall(r"/testnet/tx/([0-9a-f]{64})", report)
    assert len(hashes) == len(set(hashes)) == 34
    assert report.count("| FAILED |") == 4
    assert report.count("| SUCCESS |") == 30
    assert report.count("Friendbot creates payer") == 5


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
