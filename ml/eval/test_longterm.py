"""External visit chronology, gallery boundaries and real synthetic signature controls."""

import json
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import normalize

from data import longterm as data
from ml.eval import longterm


def test_source_population_is_separate(monkeypatch: pytest.MonkeyPatch):
    rng = np.random.default_rng(2)
    source = Mock(side_effect=lambda *_: rng.normal(0, 1e-5, (2, 4, 9600)))
    monkeypatch.setattr(longterm, "_source", source)
    monkeypatch.setattr(data, "load", lambda *_: pytest.fail("External cohort touched"))
    calibration = Mock(return_value={"cutoff": 1.2})
    monkeypatch.setattr(longterm.sealed, "fit_cutoff", calibration)
    model = longterm.train()
    assert [c.args for c in source.call_args_list] == [
        (s, v) for s in range(1, 33) for v in (1, 3)
    ]
    source.reset_mock()
    assert longterm.calibrate(model) == {"cutoff": 1.2}
    assert [c.args for c in source.call_args_list] == [
        (s, v) for s in range(33, 45) for v in (1, 2, 3)
    ]
    assert len(calibration.call_args.args[0]) == 12
    assert [longterm.visits.CAP_CHANNELS[i] for i in longterm.SOURCE_INDICES] == list(
        data.CHANNELS
    )


def test_external_roster_preserves_unusable_readings(monkeypatch: pytest.MonkeyPatch):
    owners = [Mock(), Mock(), None]
    recover = Mock(side_effect=lambda c, d, p: bool(p))
    monkeypatch.setattr(longterm, "recover_probe", recover)
    row = longterm.verify(owners, 1, {3: [1, 0, None], 4: [1, None, 0]})
    assert row["by_visit_ordinal"]["4"]["genuine"] == {
        "attempts": 2,
        "verified": 1,
        "unusable": 1,
    }
    assert row["by_visit_ordinal"]["3"]["different"] == {
        "attempts": 4,
        "verified": 1,
        "unusable": 2,
    }
    assert row["genuine_opportunities_including_failed_enrollments"] == 6
    assert row["verified_both_returns"] == 1
    assert row["enrollment_unusable"] == 1
    for owner in owners[:2]:
        owner.restore.assert_called_once()
    assert recover.call_count == 8
    with pytest.raises(ValueError, match="Incomplete"):
        longterm.verify(owners, 0, {3: [None] * 3})


@pytest.mark.slow
def test_synthetic_reading_signs_and_survives_restore(monkeypatch: pytest.MonkeyPatch):
    rng = np.random.default_rng(110)
    first = normalize(rng.normal(size=291))
    second, third, last = normalize(first + rng.normal(scale=1e-3, size=(3, 291)))
    monkeypatch.setattr(data, "PEOPLE", ("owner", "other"))
    monkeypatch.setattr(longterm, "RUNS", 1)
    pairs = Mock(return_value=None)
    monkeypatch.setattr(data, "load", pairs)
    monkeypatch.setattr(longterm, "_capture", Mock(side_effect=[first, second, None, None]))
    (gallery,), failed = longterm.issue(Mock(), 1.1)
    assert [c.args for c in pairs.call_args_list] == [
        ("owner", 1),
        ("owner", 2),
        ("other", 1),
        ("other", 2),
    ]
    row = longterm.verify(gallery, failed, {3: [third, -third], 4: [last, -last]})
    assert row["verified_both_returns"] == row["enrolled"] == 1
    for result in row["by_visit_ordinal"].values():
        assert result["genuine"]["verified"] == result["genuine"]["attempts"] == 1
        assert result["different"]["verified"] == 0
        assert result["different"]["attempts"] == 1


def test_recorded_denominators():
    report = json.loads(longterm.OUTPUT.with_name("longterm.json").read_text())
    assert report["training_subjects"] == 32
    assert report["calibration_subjects"] == 12
    assert report["external_subjects"] == 16
    assert report["calibration"]["accepted"] <= 0.01 * report["calibration"]["comparisons"]
    assert len(report["runs"]) == 3
    for row in report["runs"]:
        n = row["enrolled"]
        assert n + row["enrollment_unusable"] + row["enrollment_gate_failures"] == 16
        assert 0 <= row["verified_both_returns"] <= n
        count = 0
        assert set(row["by_visit_ordinal"]) == {"3", "4"}
        for visit in row["by_visit_ordinal"].values():
            for kind, total in (("genuine", n), ("different", n * 15)):
                assert visit[kind]["attempts"] == total
                assert visit[kind]["verified"] + visit[kind]["unusable"] <= total
            count += visit["genuine"]["verified"]
        assert count == row["genuine_verified_including_failed_enrollments"]
        assert row["genuine_opportunities_including_failed_enrollments"] == 32
