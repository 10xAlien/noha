"""Repeated counts and repeated identities are distinct properties."""

import json

import numpy as np
import pytest

from ml.eval import stability


def test_rotating_successes_cannot_inflate_consistency():
    # Every draw has one owner who passes every reading, but the owner changes.
    rows = [
        (np.array([[1, 1, 1], [0, 1, 1]], bool), np.array([1, 0])),
        (np.array([[0, 0, 1], [1, 1, 1]], bool), np.array([0, 1])),
    ]
    report = stability.summarize(rows, 3)
    assert report["owners_all"] == [1, 1]
    assert report["same_owners_all"] == 0
    assert report["owners_final_pair"] == [1, 2]
    assert report["same_owners_final_pair"] == 1
    assert report["other_attempts_per_issuance"] == 12
    assert report["other_verified"] == [1, 1]


def test_unusable_probes_and_restored_signer(monkeypatch):
    class Vault:
        device = b"first"

        def restore(self):
            second = Vault()
            second.device = b"second"
            return second

        def reopen(self):
            return self

    keys = []

    def recover(stored, key, probe):
        keys.append(key)
        return key == stored.device and probe > 0

    monkeypatch.setattr(stability, "recover_probe", recover)
    own, other = stability.check(1, [Vault()], [[-1, 1, None], [None, None, 1]])
    assert keys == [b"first", b"first", b"second"]
    assert own.tolist() == [[True, False]] and other.tolist() == [1]


@pytest.mark.parametrize(
    ("file", "external"), [("stability.json", 18), ("stability-repeat.json", 17)]
)
def test_archived_ten_issuances(file, external):
    data = json.loads((stability.independent.OUTPUT / file).read_text())
    for name, size, owners, all_readings, pair, others, cutoff in (
        ("public", 16, 15, 10, 13, 1125, stability.weighted.CUTOFF),
        ("reserved", 24, 24, external, external, 1104, stability.independent.CUTOFF),
    ):
        row = data[name]
        assert row["cutoff"] == cutoff
        assert row["issuances"] == stability.ISSUANCES == 10
        assert row["participants"] == size and row["enrolled"] == owners
        assert row["other_attempts_per_issuance"] == others
        assert row["other_verified"] == [0] * 10
        assert row["same_owners_all"] == all_readings
        assert row["same_owners_final_pair"] == pair
        assert min(row["owners_all"]) >= all_readings
        assert min(row["owners_final_pair"]) >= pair
