"""Synthetic safety regressions for individual Muse enrollment."""

import json

import numpy as np
import pytest
from noha import muse_v7 as model

from ml.eval import muse_v7 as study


def _samples(seed=77):
    rng = np.random.default_rng(seed)
    noise = lambda: rng.normal(size=(4, 18, 56))
    base = noise()
    pair = base + 0.03 * noise(), base - 0.03 * noise()
    panel = [(noise(), noise()) for _ in range(8)]
    return pair, panel, base + 0.1 * noise(), base + 0.08 * noise()


def test_frozen_protocol_and_montage():
    assert study.protocol() == json.loads(study.MANIFEST.read_bytes())
    assert model._WEIGHTS.sum() == pytest.approx(1)
    waveform = np.random.default_rng(112).normal(0, 1e-5, size=(24, 4, 1024))
    assert model.describe(waveform).shape == (4, 18, 56)
    with pytest.raises(ValueError, match="Insufficient"):
        model.describe(waveform[:-1])
    waveform[0, 0, 0] = np.nan
    with pytest.raises(ValueError, match="Insufficient"):
        model.describe(waveform)


def test_reference_bank_never_contains_claimants_or_other_new_enrollments(monkeypatch):
    def row(n):
        return np.array([n]), np.array([n + 1])

    visits = {
        (117, 1): row(8),
        (104, 2): row(6),
        (103, 1): row(4),
        (101, 2): (None, None),
        (104, 1): row(2),
        (112, 1): row(7),
    }
    monkeypatch.setattr(study, "_development", lambda: visits)
    assert [a.item() for a, b in study.references(104)] == [4]
    assert [a.item() for a, b in study.references(117)] == [4, 2, 6]
    for n in [True, 100, 120, 200]:
        with pytest.raises(ValueError, match="Unknown"):
            study.references(n)


def test_enrollment_retains_continuous_probe_and_excludes_other_directions():
    pair, refs, q, r = _samples()
    matcher = model.PersonalMuse.calibrate(pair, refs)
    initial = matcher.enroll()
    assert initial.shape == (2, 132)
    pair[0][:] = 0
    np.testing.assert_array_equal(initial, matcher.enroll())
    a, b = matcher.attempt(q), matcher.attempt(r)
    assert a is not None and b is not None
    assert np.linalg.norm(a) == pytest.approx(1)
    assert not np.allclose(a, b)
    assert all(matcher.attempt((x + y) * 0.5) is None for x, y in refs)
    assert study._screen({1: matcher}, {(1, 2): (q, r), (2, 2): (refs[0][0], None)}) == {
        "wrong_attempts": 2,
        "wrong_usable": 1,
        "original_matches": 0,
        "replay_matches": 0,
        "joint_matches": 0,
    }


def test_invalid_and_repeated_summaries_fail():
    pair, refs, q, _ = _samples()
    with pytest.raises(ValueError, match="Repeated"):
        model.PersonalMuse.calibrate((q, q.copy()), refs)
    with pytest.raises(ValueError, match="Incomplete"):
        model.PersonalMuse.calibrate(pair, refs[:5])
    m = model.PersonalMuse.calibrate(pair, refs)
    with pytest.raises(ValueError, match="Invalid"):
        m.attempt(q[:1])
    q[0, 0, 0] = np.nan
    with pytest.raises(ValueError, match="Invalid"):
        m.attempt(q)


def test_every_component_is_required():
    scores = np.array([0.2, 0.15, 0.33])
    terms = np.full(28, 0.4)
    assert model.accepted(scores, terms)
    for x in [np.array([0, 0, 0.20]), np.array([0.32, 0, 0.33]), np.array([np.nan, 0.1, 0.5])]:
        assert not model.accepted(x, terms)
    for indices in [slice(18, 20), slice(20, None), slice(3, 5)]:
        weak = terms.copy()
        weak[indices] = 0
        assert not model.accepted(scores, weak)


@pytest.mark.parametrize("strict", [False, True])
def test_refuse_signatures_on_a_single_wrong_match(monkeypatch, strict):
    pair, refs, q, r = _samples()
    m = model.PersonalMuse.calibrate(pair, refs)

    def never(*_):
        pytest.fail("No enrollment or signing after another person's match")

    monkeypatch.setattr(study, "issue", never)
    checks = study._screen({1: m}, {(2, 3): (q, r)})
    assert checks["replay_matches"] == 2
    assert checks["joint_matches"] == 2
    with pytest.raises(ValueError, match="wrong-person"):
        study._trial({1: m}, {(1, 2): (q, r)}, checks, strict=strict)


def test_repeat_requires_both_steps_and_two_calendar_returns(monkeypatch):
    from datetime import date

    from ml.eval import muse_v7_repeat as repeat

    pair, refs, q, r = _samples()
    matcher = model.PersonalMuse.calibrate(pair, refs)
    monkeypatch.setattr(study, "_models", lambda *_: {1: matcher})
    monkeypatch.setattr(study, "RUNS", 1)
    visits = {(1, 1): pair, (1, 2): (r, q), (1, 3): (q, r)}
    dates = {(1, 1): date(2025, 1, 1), (1, 2): date(2025, 2, 1), (1, 3): date(2025, 2, 1)}
    result = repeat.evaluate(visits, dates)
    assert result["eligible"] == result["stable_people"] == 0
    dates[1, 3] = date(2025, 1, 21)
    result = repeat.evaluate(visits, dates)
    assert result["eligible"] == 1
    assert result["return_day_offsets"] == {"1": [20, 31]}
    visits[1, 2] = (r, refs[1][0])
    result = repeat.evaluate(visits, dates)
    assert result["eligible"] == 1 and result["stable_people"] == 0
