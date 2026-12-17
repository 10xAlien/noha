"""Run checks with synthetic readings. The archived report uses the public recordings."""

import json
from unittest.mock import Mock

import numpy as np
import pytest
from noha import muse_v4

from ml.eval import muse_v4 as study


def test_pinned_model_checked_before_public_data(monkeypatch):
    assert json.loads(study.MANIFEST.read_text()) == study.protocol()
    monkeypatch.setattr(study, "CUTOFF", 1.0)
    monkeypatch.setattr(study.heroic, "participants", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError, match="pinned Muse v4"):
        study.check()


def test_window_starts_and_counts():
    n = muse_v4.MIN_CLEAN
    values = np.arange(2 * n)
    windows = list(study.windows(values))
    assert windows[0][0] == "full"
    assert [(label, x[0], len(x)) for label, x in windows[1:]] == [
        ("first_and_last", 0, n),
        ("first_and_last", n, n),
        ("center", n // 2, n),
        ("extended", 0, n + 8),
        ("extended", n - 8, n + 8),
        ("extended", (n - 8) // 2, n + 8),
    ]
    assert len(list(study.windows(values[:n]))) == 1
    assert len(list(study.windows(values[: n + 1]))) == 3


def test_one_date_credential_and_restored_cutoff():
    sample = np.random.default_rng(37).normal(size=64)
    local = study.issue(np.stack([sample, sample]))
    restored = local.restore()
    assert restored.commitment == local.commitment
    for row in (local, restored):
        assert row.reopen().day_profile(row.device).cutoff == muse_v4.CUTOFF
        assert study.recover_probe(row.reopen(), row.device, sample)
        assert not study.recover_probe(row.reopen(), row.device, -sample)


def test_rejections_count_and_false_acceptances_fail_the_report():
    tests = study.Comparisons()
    tests.add(None, None, [], 11)
    assert tests.readings == 1 and tests.other_attempts == 11 and tests.reached == 0
    with pytest.raises(RuntimeError, match="Incomplete signature"):
        tests.add(None, np.ones(32), [], 11)
    bad = {"readings": {"A": {"other_verified": 1}}}
    assert study.wrong_person_signed({"runs": [{"visits": {"4": bad}}], "controls": {}})
    controls = {"omitted": {"center": {"other_verified": [0, 0, 1, 0, 0]}}}
    assert study.wrong_person_signed({"runs": [], "controls": controls})


def test_recorded_signature_report_and_control_denominators():
    report = json.loads(study.OUTPUT.with_name("muse-v4.json").read_text())
    assert report["protocol"] == study.protocol()
    assert report["enrolled"] == 12
    assert report["return_days"] == 20
    assert len(report["runs"]) == study.RUNS
    assert report["same_returns_every_run"]["both_on_return_days"] == 4
    assert report["same_returns_every_run"]["people_at_least_once"] == 2
    assert not study.wrong_person_signed(report)
    for run in report["runs"]:
        slots = [s for v in run["visits"].values() for s in v["readings"].values()]
        assert sum(s["owner_attempts"] for s in slots) == 40
        assert sum(s["owner_verified"] for s in slots) == 10
        assert sum(s["other_attempts"] for s in slots) == 440
    controls = report["controls"]
    assert controls["omitted"]["full"]["other_attempts"] == 440
    assert controls["external_development"]["full"]["other_attempts"] == 432
    assert controls["external_confirmation"]["full"]["other_attempts"] == 792
    assert (
        sum(
            x["other_attempts"]
            for group in controls.values()
            for kind, x in group.items()
            if kind != "full"
        )
        == 7116
    )
