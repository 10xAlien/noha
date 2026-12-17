"""Invariants for a locked, cross-site EEG evaluation."""

import json

import numpy as np
import pytest
from noha.encoder import WINDOW

from data import dortmund
from ml.eval import independent as trial


def test_dc_removal_never_repairs_missing_signal_or_invents_epochs():
    pair = np.random.default_rng(712).normal(scale=10e-6, size=(2, 4, 15 * WINDOW))
    filtered = trial.clean(pair + 0.004)
    assert filtered is not None
    np.testing.assert_allclose(filtered, trial.clean(pair), atol=1e-15)
    truncated = pair[..., : 11 * WINDOW]
    truncated[0, 0, :WINDOW] = 0
    x = trial.clean(truncated)
    assert x is not None and x.shape == (2, 4, 10 * WINDOW)
    first, second = trial.split_first(truncated)
    np.testing.assert_array_equal(np.concatenate([first, second], axis=-1), x)
    truncated[1, 3, -WINDOW:] = 0
    assert trial.split_first(truncated) is None
    with pytest.raises(ValueError):
        trial.split_first(pair[..., :-1])


def test_whole_roster_sealed_before_followup(monkeypatch):
    calls = []

    def fake_enroll(site, index):
        calls.append(("enroll", site, index))

    def fake_probe(site, index, slot):
        calls.append(("return", site, index, slot))

    monkeypatch.setattr(trial, "enroll", fake_enroll)
    monkeypatch.setattr(trial, "probe", fake_probe)
    summary = trial.run("dortmund")
    assert calls[:24] == [("enroll", "dortmund", i) for i in range(24)]
    assert len(calls) == 72 and summary["runs"][0]["enrollment_failures"] == 24
    assert not set(dortmund.VALIDATION).intersection(dortmund.DEVELOPMENT)


@pytest.mark.parametrize(("site", "n", "readings"), [("dortmund", 24, 2), ("heroic", 12, 3)])
def test_archived_counts_include_every_other_person(site, n, readings):
    data = json.loads((trial.OUTPUT / f"{site}.json").read_text())
    assert data["cutoff"] == trial.CUTOFF
    assert data["model"] == "MarginEncoder"
    assert data["evaluation_subjects"] == n
    assert len(data["runs"]) == trial.REPLICATES
    for run in data["runs"]:
        e = run["enrolled"]
        assert 0 < e <= n and run["enrollment_failures"] == n - e
        assert len(run["by_minute"]) == readings
        others = sum(row["different_verified"] for row in run["by_minute"].values())
        if site == "heroic":
            assert others in (2, 3) and run["verified_every_reading"] == 0
        else:
            assert others == 0 and run["verified_every_reading"] in (14, 16)
        assert 0 <= run["verified_every_reading"] <= run["verified_both_final_readings"] <= e
        for row in run["by_minute"].values():
            assert row["genuine_attempts"] == e and row["different_attempts"] == e * (n - 1)
            for group in ("genuine", "different"):
                assert (
                    0
                    <= row[group + "_verified"]
                    <= row[group + "_attempts"] - row[group + "_unusable"]
                )
