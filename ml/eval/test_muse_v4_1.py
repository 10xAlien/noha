"""Check the frozen one-date study using its manifest and archived counts only."""

import json
from unittest.mock import Mock

import pytest
from noha import muse_v4_1

from data import ahn, heroic, muse_single
from ml.eval import muse_v4_1 as study


@pytest.fixture
def report():
    return json.loads(study.OUTPUT.with_name("muse-v4.1.json").read_text())


def test_release_binds_capture_model_and_signature_protocol(report, monkeypatch, tmp_path):
    monkeypatch.setattr(heroic, "CACHE", tmp_path)
    (tmp_path / heroic.FILENAME).touch()
    # Walk all parent manifests without opening the archive or downloading EEG.
    monkeypatch.setattr(heroic, "participants", lambda: tuple(range(1, 13)))
    study.check()
    protocol = report["protocol"]
    assert protocol == json.loads(study.MANIFEST.read_text()) == study.protocol()
    assert set(protocol["sha256"]) == {
        "ml/models/muse-v4.json",
        "data/muse_single.py",
        "services/neuro/noha/muse_v4_1.py",
        "ml/eval/muse_v4_1.py",
        "ml/eval/recovery.py",
        "ml/eval/sealed.py",
        "services/neuro/noha/vault/gate.py",
    }
    assert study.OneDayMuse is muse_v4_1.OneDayMuse
    assert (
        protocol["minimum_clean_epochs"] == muse_single.MIN_CLEAN == muse_v4_1.MIN_CLEAN == 24
    )
    assert protocol["sealed_cutoff"] == muse_v4_1.CUTOFF == 1.90
    assert report["dataset"] == "HEROIC Muse 2 + Ahn Muse 2 controls"
    assert protocol["dataset_sha256"] == heroic.SHA256
    assert protocol["source_manifest_sha256"] == ahn.MANIFEST_SHA256
    assert protocol["fit"] == [2] and protocol["enroll"] == 2
    assert protocol["evaluate"] == [4, 5] and protocol["restore_before"] == 5
    assert protocol["runs"] == len(report["runs"]) == 5


def test_cutoff_drift_stops_before_source_access(monkeypatch):
    monkeypatch.setattr(study, "CUTOFF", study.muse_v4.CUTOFF)
    monkeypatch.setattr(heroic, "participants", Mock(side_effect=AssertionError))
    monkeypatch.setattr(muse_single, "load", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError, match=r"pinned Muse v4\.1"):
        study.report()


def test_both_readings_on_each_later_visit(report):
    assert report["enrolled"] == 12
    assert report["return_days"] == 20
    stable = {
        "both_on_return_days": 7,
        "people_at_least_once": 4,
        "people_every_available_day": 4,
        "people_both_days": 3,
    }
    assert report["same_returns_every_run"] == stable
    assert not study.wrong_person_signed(report)
    for run in report["runs"]:
        assert {key: run[key] for key in stable} == stable
        assert set(run["visits"]) == {"4", "5"}
        for day, people, successes in (("4", 12, 4), ("5", 8, 3)):
            visit = run["visits"][day]
            assert visit["both"] == successes
            assert set(visit["readings"]) == {"A", "B"}
            for slot in visit["readings"].values():
                assert slot["owner_verified"] == successes
                assert slot["owner_attempts"] == people
                assert slot["owner_rejected_before_gate"] == people - successes
                assert slot["other_verified"] == 0
                assert slot["other_attempts"] == people * 11
                assert slot["other_rejected_before_gate"] == (people - successes) * 11


def test_all_control_windows_and_wrong_person_denominators(report):
    # Each triple counts recordings, recordings reaching recovery and owner signatures.
    expected = {
        "enrolled": [(60, 10, 10), (30, 7, 7), (84, 21, 19)],
        "omitted": [(40, 1, 0), (60, 0, 0), (30, 0, 0), (84, 0, 0)],
        "external_development": [(36, 0, 0), (62, 0, 0), (31, 0, 0)],
        "external_confirmation": [(66, 0, 0), (128, 0, 0), (64, 0, 0)],
    }
    windows = ["full", "first_and_last", "center", "extended"]
    assert report["protocol"]["controls"] == windows
    assert set(report["controls"]) == set(expected)
    for group, counts in expected.items():
        rows = report["controls"][group]
        # The enrolled full readings are in visits. Ahn clips have at most 28 epochs.
        start = int(group == "enrolled")
        names = windows[start : start + len(counts)]
        assert set(rows) == set(names)
        for name, (size, reached, verified) in zip(names, counts, strict=True):
            row = rows[name]
            assert row["readings"] == size and row["reached"] == reached
            assert row["owner_attempts"] == (size if group == "enrolled" else 0)
            assert row["owner_verified"] == [verified] * study.RUNS
            others = 12 if group.startswith("external") else 11
            assert row["other_attempts"] == size * others
            assert row["other_verified"] == [0] * study.RUNS


def test_cold_cache_never_downloads(tmp_path, monkeypatch):
    from ml.eval import muse_v4_stress

    monkeypatch.setattr(heroic, "CACHE", tmp_path)
    monkeypatch.setattr(heroic, "_download", Mock(side_effect=AssertionError))
    with pytest.raises(FileNotFoundError, match="local HEROIC"):
        study.report()
    with pytest.raises(FileNotFoundError, match="local HEROIC"):
        muse_v4_stress.report(False, True)
