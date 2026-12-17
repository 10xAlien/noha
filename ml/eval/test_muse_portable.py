"""Fast local tests. Use synthetic descriptors to exercise every comparison and refusal."""

import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from ml.eval import muse_portable as study


def _reading(person, slot):
    return np.array([person, slot])


def _pair(person):
    return _reading(person, 0), _reading(person, 1)


def _fake_gate(monkeypatch):
    events = []
    issued = []

    def credential(owner, restored=False):
        def restore():
            assert not restored
            events.append((owner, "restore"))
            return credential(owner, True)

        return SimpleNamespace(restore=restore, reopen=lambda: owner, device=restored)

    def issue(pair, cutoff):
        assert cutoff == 1.95
        owner = pair[0, 0]
        np.testing.assert_array_equal(pair, np.stack(_pair(owner)) * [1, 10])
        issued.append(owner)
        return credential(owner)

    def recover(owner, restored, probe):
        # "embedding" marks the slot by multiplying it by ten.
        person, slot = probe
        events.append((owner, person, slot, restored))
        return owner == person

    monkeypatch.setattr(study, "issue", issue)
    monkeypatch.setattr(study, "recover_probe", recover)
    monkeypatch.setattr(study.model, "embedding", lambda x: x * [1, 10])
    monkeypatch.setattr(study.model, "matches", lambda a, b, x: a[0] == b[0] == x[0])
    return issued, events


def test_clean_chronological_halves_and_short_readings(monkeypatch):
    x = np.random.default_rng(7).normal(0, 10e-6, (50, 4, 1024))
    timing = np.arange(len(x)) == 3
    capture = study.universe.Capture(
        datetime(2023, 1, 1),
        x.transpose(1, 0, 2).reshape(4, -1),
        timing,
        np.zeros(len(x), bool),
        200,
        0.01,
    )
    used = []

    def transform(epochs):
        used.append(epochs)
        return np.ones(study.model.WIDTH)

    monkeypatch.setattr(study.model, "transform", transform)
    a, b = study._halves(capture, set())
    assert a is not None and b is not None
    np.testing.assert_array_equal(used[0], x[~timing][:24])
    np.testing.assert_array_equal(used[1], x[~timing][24:])
    assert study._describe(x[:23], set()) is None
    assert study._describe(x[:0], set()) is None
    assert len(used) == 2
    seen = set()
    study._describe(x[:24], seen)
    with pytest.raises(ValueError, match="Repeated"):
        study._describe(x[23:47], seen)
    with pytest.raises(ValueError, match="native"):
        study._describe(x[:2, :3], set())
    x[0, 1, 1] = np.nan
    with pytest.raises(ValueError, match="pre-screened"):
        study._describe(x[:2], set())


def test_single_owner_issuance_held_out_roster_and_missing_quality(monkeypatch):
    issued, events = _fake_gate(monkeypatch)
    cohort = study.Study(
        {101: _pair(101), 113: _pair(113), 114: (None, _reading(114, 1))},
        {(101, 2): (_reading(101, 0), None), (113, 2): _pair(113), (114, 2): _pair(114)},
        {(101, 2): 3, (113, 2): 5, (114, 2): 3},
        (2, 1),
    )
    report = study.evaluate(cohort, held_out=True)
    assert issued == [101, 113] * 5
    assert (
        events
        == [
            (101, 101, 0, False),
            (101, "restore"),
            (113, 113, 0, False),
            (113, "restore"),
            (113, 113, 10, True),
        ]
        * 5
    )
    assert report["people"] == 3 and report["enrolled"] == 2
    assert report["eligible_return_days"] == 1
    assert report["same_returns_every_run"]["people_every_available_day"] == 1
    for run in report["runs"]:
        assert run["owner_pairs_rejected"] == 2
        assert run["owner"]["cohort_readings"] == 6
        assert run["owner"]["unavailable_enrollment"] == 2
        assert run["owner"]["short_probes"] == 1
        assert run["owner"]["verified"] == run["owner"]["usable_comparisons"] == 3
        assert run["owner"]["both_verified"] == run["both_on_return_days"] == 1
        assert run["other"]["cohort_readings"] == 12
        assert run["other"]["against_enrolled"] == 8
        assert run["other"]["usable_comparisons"] == 7
        assert run["other"]["rejected"] == 12
    held = report["held_out"]
    assert held["people"] == 2 and held["enrolled"] == 1
    assert held["runs"][0]["other"]["cohort_readings"] == 4
    assert held["runs"][0]["other"]["usable_comparisons"] == 2
    assert not study.wrong_match({"sites": {"synthetic": report}})


@pytest.mark.parametrize("verified", [False, True])
def test_wrong_match_from_unenrolled_person_after_short_a_always_fails(monkeypatch, verified):
    _fake_gate(monkeypatch)
    cohort = study.Study(
        {1: _pair(1), 2: (None, None)},
        {(1, 2): _pair(1), (2, 2): (None, _reading(2, 1))},
        {(1, 2): 1, (2, 2): 2},
        (2, 1),
    )
    monkeypatch.setattr(study.model, "matches", lambda a, b, x: True)
    if verified:
        monkeypatch.setattr(study, "recover_probe", lambda *args: True)
    report = study.evaluate(cohort)
    for run in report["runs"]:
        counts = run["other"]
        assert counts["short_probes"] == counts["raw_matches"] == 1
        assert counts["verified"] == int(verified)
        assert counts["rejected_by_gate"] == int(not verified)
    assert study.wrong_match({"sites": {"synthetic": report}})


def test_restore_before_fifth_visit_and_same_returns_across_runs(monkeypatch):
    issued, events = _fake_gate(monkeypatch)
    cohort = study.Study(
        {1: _pair(1), 2: _pair(2)},
        {(1, 5): _pair(1), (1, 4): _pair(1), (2, 4): _pair(2)},
        {(1, 5): 6, (1, 4): 3, (2, 4): 3},
        (5, 0),
    )
    original = study.recover_probe

    def recover(owner, restored, probe):
        ok = original(owner, restored, probe)
        return ok and not (len(issued) == 3 and restored)

    monkeypatch.setattr(study, "recover_probe", recover)
    report = study.evaluate(cohort)
    assert events[:5] == [
        (1, 1, 0, False),
        (1, 1, 10, False),
        (1, "restore"),
        (1, 1, 0, True),
        (1, 1, 10, True),
    ]
    assert [run["both_on_return_days"] for run in report["runs"]] == [3, 2, 3, 3, 3]
    assert report["same_returns_every_run"] == {
        "both_on_return_days": 2,
        "people_at_least_once": 2,
        "people_every_available_day": 1,
        "people_both_days": 0,
    }


def test_invalid_dates_missing_archive_and_nonboolean_match_stop(tmp_path, monkeypatch):
    monkeypatch.setattr(study.heroic, "CACHE", tmp_path)
    monkeypatch.setattr(study.heroic, "_download", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError, match="local HEROIC"):
        study._heroic()
    first = SimpleNamespace(start=datetime(2022, 1, 1))
    later = SimpleNamespace(start=first.start + timedelta(hours=4))
    with pytest.raises(ValueError, match="chronology"):
        study._universe(iter([(101, 1, first, later)]), (101,))
    monkeypatch.setattr(study.model, "matches", lambda *args: np.nan)
    with pytest.raises(ValueError, match="boolean"):
        study._challenge(None, *_pair(101), _reading(101, 0))


def test_source_protocol_pins_and_frozen_defaults():
    protocol = study.protocol(True)
    assert protocol["runs"] == 5 and protocol["minimum_clean_epochs"] == 24
    assert protocol["sealed_cutoff"] == 1.95
    assert protocol["sha256"]["data/universe.json"] == study.universe.MANIFEST_SHA256
    assert protocol["sha256"]["data/universe_wild.json"] == study.universe_wild.MANIFEST_SHA256
    assert protocol["heroic"]["archive_sha256"] == study.heroic.SHA256
    assert study.protocol(False)["heroic"] is None
    json.dumps(protocol, allow_nan=False)
