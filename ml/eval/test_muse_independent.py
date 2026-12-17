"""Check the independent study without EEG downloads or enrolled credentials."""

import json
from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from ml.eval import muse_independent as study


def test_independent_recording_intervals_and_rosters():
    enrollment, probes = study.MONTH_SLOTS[:2], study.MONTH_SLOTS[2:]
    assert study.MONTH_PEOPLE == tuple(range(45, 61))
    assert {session for session, _ in enrollment} == {1, 2}
    assert {session for session, _ in probes} == {3}
    assert not set(probes[0][1]).intersection(probes[1][1])
    assert study.dortmund.VISITS == ((1, "pre"), (1, "post"), (2, "pre"), (2, "post"))
    assert len(set(study.dortmund_extended.PEOPLE)) == 24
    assert len(study.dortmund_extended.manifest()) == 192
    assert study._month_pins()


def test_ahn_orders_by_capture_time_and_rejects_crossing_dates_or_overlap(tmp_path):
    def fake_header(task, time, date="10.02.24"):
        path = tmp_path / task
        path.write_bytes(bytes(168) + date.encode() + time.encode())
        return path

    files = {
        "BT": fake_header("BT", "08.10.00"),
        "EB": fake_header("EB", "08.00.00"),
        "MVC": fake_header("MVC", "08.35.00"),
        "MVO": fake_header("MVO", "08.20.00"),
    }
    assert study._chronology(files) == ("EB", "BT", "MVO", "MVC")
    fake_header("BT", "08.03.03")
    with pytest.raises(ValueError, match="nonoverlapping"):
        study._chronology(files)
    fake_header("BT", "08.10.00", "11.02.24")
    with pytest.raises(ValueError, match="same-date"):
        study._chronology(files)


def test_missing_or_modified_local_files_stop_instead_of_downloading(tmp_path, monkeypatch):
    monkeypatch.setattr(study.visits, "CACHE", tmp_path)
    monkeypatch.setattr(study.dortmund_extended, "CACHE", tmp_path)
    monkeypatch.setattr(study.visits, "fetch", Mock(side_effect=AssertionError))
    monkeypatch.setattr(study.dortmund, "fetch", Mock(side_effect=AssertionError))
    for load, person in ((study.month, 45), (study.years, 0)):
        with pytest.raises(ValueError, match="incomplete local"):
            load(person, 1)
    path = tmp_path / "recording"
    path.write_bytes(b"abc")
    with pytest.raises(ValueError, match="Checksum"):
        study._checked(path, sha256(b"abc!").hexdigest(), 3)


@pytest.mark.parametrize("rate", (160, 500))
def test_a_minute_provides_fifteen_epoch_candidates_per_condition(rate):
    volts = np.random.default_rng(7).normal(0, 12e-6, size=(4, 60 * rate))
    assert study._epochs(volts, rate).shape == (15, 4, 1024)
    volts[1] = 0
    assert len(study._epochs(volts, rate)) == 0
    with pytest.raises(ValueError, match="one minute"):
        study._epochs(volts[:, :-1], rate)


def test_known_and_unenrolled_attempts_and_restore(monkeypatch):
    # A synthetic key accepts whoever supplies its number. Person 3 has no vault.
    def row(n):
        return SimpleNamespace(restore=lambda: row(n + 10), reopen=lambda: n, device=b"")

    monkeypatch.setattr(study, "recover_probe", lambda key, _, x: key == x)
    probes = {1: [1, 11], 2: [None, 12], 3: [None, 11]}
    run, passed = study.challenges({1: row(1), 2: row(2)}, probes)
    assert passed == {1}
    first, second = run["readings"].values()
    assert first["owner_attempts"] == second["owner_attempts"] == 2
    assert first["other_attempts"] == second["other_attempts"] == 4
    assert first["owner_rejected_before_gate"] == 1
    assert first["other_rejected_before_gate"] == 3
    assert second["owner_verified"] == 2
    assert second["other_verified"] == 1
    assert study.wrong_person_signed({"sites": {"sample": {"runs": [run]}}})


def test_whole_gallery_issued_before_either_return_reading(monkeypatch):
    issued = []

    def issue(x, cutoff):
        issued.append((x, cutoff))
        return object()

    def load(person, slot):
        if slot > 2:
            assert len(issued) == study.RUNS * 3
        return np.full((1 if person > 3 else 2,), slot)

    def fit(pairs):
        assert len(pairs) == 3 and all(a[0] == 1 and b[0] == 2 for a, b in pairs)
        return SimpleNamespace(enroll=lambda pair: pair, probe=lambda x: x)

    profile = SimpleNamespace(OneDayMuse=SimpleNamespace(fit=fit), MIN_CLEAN=2, CUTOFF=1.8)
    monkeypatch.setattr(study, "issue", issue)
    monkeypatch.setattr(study, "challenges", lambda *args: ({}, {1}))
    result = study.evaluate(profile, (1, 2, 3, 4), load)
    assert result["enrolled"] == 3 and result["people"] == 4
    assert result["both_every_run"] == 1
    assert all(value == profile.CUTOFF for _, value in issued)


def test_archived_profiles_match_protocol_and_denominators():
    from noha import muse_v4, muse_v4_1

    cohorts = {"ds004148": 16, "ds005385": 24, "ahn_same_day": 15}
    for version, profile in (("v4", muse_v4), ("v4.1", muse_v4_1)):
        path = study.ROOT / "ml" / "metrics" / f"muse-{version}-independent.json"
        report = json.loads(path.read_text())
        assert report["protocol"] == study.protocol(profile)
        assert not study.wrong_person_signed(report)
        assert set(report["sites"]) == set(cohorts)
        assert report["sites"]["ahn_same_day"]["incomplete"] == 3
        for name, site in report["sites"].items():
            assert len(site["runs"]) == study.RUNS
            assert site["people"] == cohorts[name]
            assert 0 < site["enrolled"] <= site["people"]
            for run in site["runs"]:
                assert set(run["readings"]) == {"A", "B"}
                assert site["both_every_run"] <= run["both"]
                for reading in run["readings"].values():
                    assert run["both"] <= reading["owner_verified"]
                    assert reading["owner_attempts"] == site["enrolled"]
                    assert reading["other_attempts"] == (cohorts[name] - 1) * site["enrolled"]
                    for group in ("owner", "other"):
                        reached = (
                            reading[f"{group}_attempts"]
                            - reading[f"{group}_rejected_before_gate"]
                        )
                        assert 0 <= reading[f"{group}_verified"] <= reached
