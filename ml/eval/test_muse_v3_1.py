"""Protocol lock and distinct starts for shifted challenges."""

import json

import numpy as np
import pytest

from ml.eval import muse_v3_1 as study


def test_manifest_precedes_any_model_access(monkeypatch):
    assert json.loads(study.MANIFEST.read_text()) == study.protocol()
    monkeypatch.setattr(study, "MIN_PROBE", 24)
    with pytest.raises(ValueError, match="pinned Muse quorum"):
        study.report()


def test_probe_lengths_cover_all_previous_short_clips():
    windows = list(study.windows(np.arange(50)))
    assert len(windows) == 16
    assert windows[0][0] == "full"
    for length in (12, 24, 32, 36, 48):
        samples = [x for name, x in windows if name == f"{length}_epochs"]
        assert {x[0] for x in samples} == {0, 50 - length, (50 - length) // 2}
        assert all(len(x) == length for x in samples)
    starts = [x[0] for name, x in study.windows(np.arange(37)) if name == "36_epochs"]
    assert starts == [0, 1]


def test_five_signature_sets_and_shortened_control_counts():
    result = json.loads(study.OUTPUT.with_name("muse-v3.1.json").read_text())
    assert result["protocol"] == study.protocol()
    assert result["enrolled"] == 12 and result["return_days"] == 20
    assert len(result["runs"]) == study.RUNS
    assert not study.wrong_person_signed(result)
    assert result["same_returns_every_run"] == {
        "both_on_return_days": 11,
        "people_at_least_once": 8,
        "people_every_available_day": 5,
        "people_both_days": 3,
    }
    for run in result["runs"]:
        readings = [s for v in run["visits"].values() for s in v["readings"].values()]
        assert sum(s["owner_attempts"] for s in readings) == 40
        assert sum(s["owner_verified"] for s in readings) == 22
        assert sum(s["other_attempts"] for s in readings) == 440
    groups = result["controls"]
    assert groups["omitted"]["full"]["other_attempts"] == 440
    assert groups["external_development"]["full"]["other_attempts"] == 432
    assert groups["external_confirmation"]["full"]["other_attempts"] == 792
    shifted = 0
    for windows in groups.values():
        for key, scores in windows.items():
            if key in ("12_epochs", "24_epochs", "32_epochs"):
                assert scores["reached"] == 0
            if key != "full":
                shifted += scores["other_attempts"]
    assert shifted == 16466
