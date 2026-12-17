"""Public recording partition and calendar metadata tests, offline by default."""

from datetime import date
from pathlib import Path

import numpy as np
import pytest

from data import chronology, holdout, longterm


def test_distinct_rosters_and_visits():
    assert set(holdout.PEOPLE).isdisjoint(longterm.PEOPLE)
    assert len(holdout.manifest()) == 104
    for person in holdout.PEOPLE:
        assert [holdout.path_for(person, k, "CE").split("/")[1] for k in range(1, 5)] == [
            "ses-V0",
            "ses-V1",
            "ses-V2",
            "ses-V3",
        ]
    with pytest.raises(ValueError, match="Unsupported"):
        holdout.load(longterm.PEOPLE[0], 1)


@pytest.mark.parametrize("column", [1, 2])
def test_prevent_reusing_a_development_signal(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, column: int
):
    rows = holdout.MANIFEST.read_text().splitlines()
    first = rows[0].split()
    first[column] = longterm.MANIFEST.read_text().splitlines()[0].split()[column]
    path = tmp_path / "pins"
    path.write_text("\n".join([" ".join(first), *rows[1:]]))
    monkeypatch.setattr(holdout, "MANIFEST", path)
    with pytest.raises(ValueError, match="overlapping"):
        holdout.manifest()


def test_acquisition_date_requires_agreement_and_both_conditions(
    monkeypatch: pytest.MonkeyPatch,
):
    common = b"filename\tacq_time\neeg/sub_task-OE_eeg.eeg\t2020-02-01T08:01:30\n"
    closed = b"eeg/sub_task-CE_eeg.eeg\t2020-02-01T08:03:00\n"
    monkeypatch.setattr(longterm, "fetch", lambda _: common + closed)
    assert chronology.scan_date("test") == date(2020, 2, 1)
    for wrong in [
        common,
        b"filename\neeg/sub_task-CE_eeg.eeg\n",
        common + closed.replace(b"-01T", b"-02T"),
    ]:
        monkeypatch.setattr(longterm, "fetch", lambda _, response=wrong: response)
        assert chronology.scan_date("test") is None


def test_calendar_audit_preserves_missing_and_reversed_dates():
    days = [date(2020, 1, k) for k in range(1, 5)]
    result = chronology.summary([days, [days[1], days[0], None, None]])
    assert result["strictly_ordered_and_complete"] == result["complete"] == 1
    assert result["dated_visits"] == 6
    assert result["ordinal_pairs"]["1_to_2"] == {
        "available": 2,
        "positive": 1,
        "minimum_days": -1,
        "maximum_days": 1,
    }


@pytest.mark.slow
def test_cached_holdout_readings_are_distinct(monkeypatch: pytest.MonkeyPatch):
    if any(not (longterm.CACHE / (Path(k).stem + ".f32")).exists() for k in holdout.manifest()):
        pytest.skip("Missing optional ds007176 holdout cache")
    monkeypatch.setattr(longterm, "fetch", lambda *_: pytest.fail("Damaged cache"))
    for person in holdout.PEOPLE:
        visits = [holdout.load(person, ordinal) for ordinal in range(1, 5)]
        assert np.stack(visits).shape == (4, 2, 4, 9600)
        assert np.isfinite(visits).all()
        assert len({condition.tobytes() for visit in visits for condition in visit}) == 8
