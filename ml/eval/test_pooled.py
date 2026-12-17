"""Keep disjoint pooling and sealed credential checks aligned."""

import json
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import normalize

from ml.eval import crossday, pooled


def test_pool_only_complete_readings():
    a, b = np.eye(2)
    assert pooled.combine(a, None) is pooled.combine(None, b) is None
    np.testing.assert_allclose(pooled.combine(a, b), normalize(a + b))
    with pytest.raises(ValueError):
        pooled.combine(a, -a)


def test_disjoint_pairs_and_enrollment_before_probe(monkeypatch):
    capture = Mock(return_value=np.ones(291))
    model = Mock()
    monkeypatch.setattr(pooled.joint, "train", lambda: model)
    monkeypatch.setattr(pooled, "calibrate", lambda m: {"cutoff": 1.5})
    monkeypatch.setattr(crossday, "capture", capture)

    def issue(m, cutoff, runs):
        capture.assert_not_called()
        assert m is model and cutoff == 1.5 and runs == 3
        return [[None] * 16] * 3

    monkeypatch.setattr(pooled.sealed, "issue", issue)
    out = pooled.report()
    assert out["paired_minutes_by_end"] == {"2": [1, 2], "5": [4, 5]}
    assert [call.args[1:] for call in capture.call_args_list] == [
        (person, 3, minute)
        for pair in ((1, 2), (4, 5))
        for person in range(45, 61)
        for minute in pair
    ]


def test_report_denominators_and_repeated_owners():
    snapshot = json.loads(pooled.OUTPUT.with_name("pooled.json").read_text())
    assert snapshot["calibration"]["comparisons"] == 605
    for run in snapshot["runs"]:
        assert run["verified_both_final_readings"] == run["verified_every_reading"]
        n = run["enrolled"]
        assert n + run["enrollment_failures"] == 16
        for row in run["by_minute"].values():
            assert row["genuine_attempts"] == n
            assert row["different_attempts"] == n * 15
            assert run["verified_every_reading"] <= row["genuine_verified"] <= n
