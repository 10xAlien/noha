"""The long enrollment profiles always use shorter, independent return readings."""

import json

import numpy as np
import pytest
from noha import recordings, weighted
from noha.crossday import EPOCHS, MIN_CLEAN, reading
from noha.encoder import WINDOW
from noha.extended import CUTOFF, ExtendedEncoder, quality
from noha.margin import MarginEncoder
from noha.recordings import load_mixed

from data import dortmund, dortmund_extended
from ml.eval import extended, independent, reserved


@pytest.mark.parametrize("encoder", [ExtendedEncoder, weighted.WeightedEncoder])
def test_long_enrollment_preserves_aligned_quality_and_single_probes(encoder):
    model = encoder(MarginEncoder(load_mixed()))
    pair = np.random.default_rng(71).normal(scale=8e-6, size=(2, 4, 2 * EPOCHS * WINDOW))
    pair[0, 1, : 5 * WINDOW] = 0
    pair[1, 3, -5 * WINDOW :] = 0
    good = quality(pair).all(axis=1)
    assert good.sum() == 2 * MIN_CLEAN
    vector = model.enroll(pair)
    assert vector.shape == (1347,) and np.linalg.norm(vector) == pytest.approx(1)
    changed = pair.copy()
    changed[0, 2, : 5 * WINDOW] = 1
    np.testing.assert_array_equal(model.enroll(changed), vector)
    with pytest.raises(ValueError, match="one-minute"):
        reading(model, pair)
    probe = pair[..., : EPOCHS * WINDOW]
    assert np.linalg.norm(reading(model, probe)) == pytest.approx(1)
    for invalid in (probe, np.stack([pair[0], pair[0]]), pair.astype(int), pair * np.nan):
        with pytest.raises(ValueError, match="distinct"):
            model.enroll(invalid)
    pair[0, 0, 10 * WINDOW : 11 * WINDOW] = 0
    with pytest.raises(ValueError, match="usable"):
        model.enroll(pair)


def test_external_preprocessing_agrees_with_vault():
    x = np.random.default_rng(85).normal(0.003, 8e-6, (2, 4, EPOCHS * WINDOW))
    x[0, 3, :WINDOW] = 0
    model = MarginEncoder(load_mixed())
    cleaned = independent.clean(x)
    assert cleaned is not None
    assert recordings.EXTERNAL_CUTOFF == independent.CUTOFF
    np.testing.assert_allclose(recordings._encode(model, x), model.embed(cleaned))


@pytest.mark.parametrize("use_weighting", [False, True])
def test_all_issuances_precede_followup(monkeypatch, use_weighting):
    issued = []
    later = []

    def enrollment(person, model):
        assert isinstance(model, weighted.WeightedEncoder) is use_weighting
        assert not later
        issued.append(person)

    def capture(model, person, session, minute):
        assert issued == list(range(45, 61))
        assert session == 3
        later.append((person, minute))

    monkeypatch.setattr(extended, "first_day", enrollment)
    monkeypatch.setattr(extended.crossday, "capture", capture)
    report = extended.report(use_weighting=use_weighting)
    assert later == [(p, m) for m in range(1, 6) for p in range(45, 61)]
    assert report["cutoff"] == (weighted.CUTOFF if use_weighting else CUTOFF)
    assert all(run["enrollment_failures"] == 16 for run in report["runs"])
    issued.clear()
    later.clear()

    def second_visit(person, ordinal):
        assert issued == list(dortmund_extended.PEOPLE)
        later.append((person, ordinal))
        return np.zeros((2, 4, 9600))

    monkeypatch.setattr(reserved, "first_day", enrollment)
    monkeypatch.setattr(dortmund_extended, "load", second_visit)
    monkeypatch.setattr(independent, "clean", lambda _: None)
    second = reserved.report(use_weighting=use_weighting)
    assert not set(issued).intersection(dortmund.PEOPLE)
    assert len(later) == 48 and {ordinal for _, ordinal in later} == {3, 4}
    assert second["cutoff"] == independent.CUTOFF
    assert all(run["enrollment_failures"] == 24 for run in second["runs"])


def test_snapshots_count_all_attempts():
    for name in ("extended", "weighted", "reserved", "reserved-weighted"):
        data = json.loads((independent.OUTPUT / f"{name}.json").read_text())
        cohort = name.startswith("reserved")
        use_weighting = name.endswith("weighted")
        assert data["model"] == ("WeightedEncoder" if use_weighting else "ExtendedEncoder")
        assert data["cutoff"] == (
            independent.CUTOFF if cohort else weighted.CUTOFF if use_weighting else CUTOFF
        )
        assert data["enrollment_seconds_per_condition_per_session"] == 120
        assert data["seconds_per_condition"] == 60
        size = 24 if cohort else 16
        assert data["evaluation_subjects"] == size
        assert len(data["runs"]) == 3
        for run in data["runs"]:
            enrolled = run["enrolled"]
            assert enrolled + run["enrollment_failures"] == size
            assert enrolled == (24 if cohort else 15)
            if cohort:
                assert run["verified_every_reading"] == (14 if use_weighting else 18)
            elif use_weighting:
                assert run["verified_every_reading"] == 10
                assert run["verified_both_final_readings"] in (13, 14)
            else:
                assert run["verified_every_reading"] in (9, 10)
            rows = run["by_minute"]
            assert sum(row["different_verified"] for row in rows.values()) == 0
            assert sum(row["different_unusable"] for row in rows.values()) == (
                46 if cohort else 14
            )
            assert sum(row["genuine_unusable"] for row in rows.values()) == (2 if cohort else 1)
            assert set(rows) == set("45" if cohort else "12345")
            for row in rows.values():
                assert row["genuine_attempts"] == enrolled
                assert row["different_attempts"] == enrolled * (size - 1)
                for group in ("genuine", "different"):
                    assert (
                        row[group + "_verified"] + row[group + "_unusable"]
                        <= row[group + "_attempts"]
                    )
