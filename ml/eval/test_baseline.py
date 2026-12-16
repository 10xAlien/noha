"""Small synthetic checks plus an optional full cached-data reproduction test."""

import json

import numpy as np
import pytest

from data.eegmmidb import CACHE
from ml.eval import baseline as b


def test_feature_windows_are_disjoint() -> None:
    x = np.random.default_rng(0).standard_normal((4, 60 * b.SAMPLE_RATE)) * 1e-6
    first = b.features(x)
    assert first.shape == (15, 30)
    assert np.isfinite(first).all()
    x[0, b.WINDOW :] *= 2
    np.testing.assert_allclose(b.features(x)[0], first[0])
    with pytest.raises(ValueError, match="complete"):
        b.features(x[:, :-1])
    with pytest.raises(ValueError, match="Flat"):
        b.features(np.zeros_like(x))


def test_pooled_trials_and_ties() -> None:
    # Identical conditions for each synthetic subject, orthogonal vectors between subjects.
    cohort = np.broadcast_to(np.eye(3)[:, None, None, :], (3, 2, 15, 3))
    result = b.trials(cohort, 3)
    np.testing.assert_array_equal(result.genuine, np.ones((3, 5)))
    np.testing.assert_array_equal(result.impostor, np.zeros((3, 10)))
    assert result.equal_error_rate() == 0
    assert b.Trials(result.impostor, result.genuine).equal_error_rate() == 1
    assert b.Trials(result.genuine, result.genuine).equal_error_rate() == 0.5
    with pytest.raises(ValueError, match="complete"):
        b.trials(cohort, 2)


def test_threshold_rejects_tied_scores_at_boundary() -> None:
    negatives = np.arange(200, dtype=float)
    trials = b.Trials(np.ones(2), negatives)
    assert (negatives >= trials.cutoff()).sum() == 2
    negatives[-3:] = 199
    assert (negatives >= trials.cutoff()).sum() == 0


def test_split_is_checked_before_download(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(b, "HELD_OUT", b.CALIBRATION)
    with pytest.raises(ValueError, match="overlap"):
        b.report()


def test_results_are_repeatable_aggregates() -> None:
    calibration, test = np.random.default_rng(42).normal(size=(2, 6, 2, 15, 30))
    metrics = b.evaluate(calibration, test)
    assert metrics == b.evaluate(calibration, test)
    assert metrics["baseline_4s_genuine_trials"] == 90
    assert metrics["baseline_4s_impostor_trials"] == 450
    assert metrics["baseline_12s_genuine_trials"] == 30
    assert metrics["baseline_12s_impostor_trials"] == 150
    for name, value in metrics.items():
        if not name.endswith("_trials"):
            assert 0 <= value <= 1


@pytest.mark.slow
def test_reproduce_cached_pilot() -> None:
    for subject in [*b.CALIBRATION, *b.HELD_OUT]:
        for run in (1, 2):
            if not (CACHE / f"S{subject:03}R{run:02}.edf").exists():
                pytest.skip("Run make eval to cache the public recordings")
    assert b.report() == json.loads(b.OUTPUT.read_text())
