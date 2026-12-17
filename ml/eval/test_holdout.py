"""Offline site-adjustment, calibration and credential-boundary checks."""

import json
from itertools import combinations
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import normalize
from noha.joint import DIMENSIONS

from data import holdout as data
from data import longterm
from ml.eval import holdout


def test_whitening_is_symmetric_with_declared_regularization():
    rng = np.random.default_rng(18)
    x = normalize(rng.standard_normal((16, 4, DIMENSIONS)))
    adjustment = holdout.Adjustment.fit(x)
    cov = np.cov(x.reshape(-1, DIMENSIONS), rowvar=False, bias=True)
    expected = cov + 3 * np.trace(cov) / DIMENSIONS * np.eye(DIMENSIONS)
    w = adjustment.transform
    np.testing.assert_allclose(w @ expected @ w, np.eye(DIMENSIONS), atol=1e-12)
    np.testing.assert_allclose(w, w.T, atol=1e-12)
    np.testing.assert_allclose(np.linalg.norm(adjustment.apply(x), axis=-1), 1)
    with pytest.raises(ValueError):
        holdout.Adjustment.fit(x[:, :3])
    with pytest.raises(ValueError):
        holdout.Adjustment.fit(np.zeros_like(x))


def test_development_uses_first_site_group_only(monkeypatch: pytest.MonkeyPatch):
    load = Mock(return_value=np.ones(DIMENSIONS))
    monkeypatch.setattr(longterm, "load", load)
    monkeypatch.setattr(data, "load", lambda *_: pytest.fail("Held-out participant accessed"))
    monkeypatch.setattr(holdout.original, "_capture", lambda _, v: v)
    assert holdout.development(Mock()).shape == (16, 4, DIMENSIONS)
    assert [call.args for call in load.call_args_list] == [
        (person, k) for person in longterm.PEOPLE for k in (1, 2, 3, 4)
    ]


def test_pair_calibration_excludes_the_two_scored_people(monkeypatch: pytest.MonkeyPatch):
    x = np.arange(4 * 4 * DIMENSIONS).reshape(4, 4, DIMENSIONS)
    fit = Mock()
    fit.return_value.apply.side_effect = lambda pair: pair
    monkeypatch.setattr(holdout.Adjustment, "fit", fit)
    monkeypatch.setattr(holdout.drift, "mask", lambda *_: b"synthetic")
    monkeypatch.setattr(holdout.drift, "_confidence", lambda *_: 1.19)
    checks = holdout.check_development(x)
    assert checks["different_comparisons"] == checks["repeated_genuine_comparisons"] == 24
    assert checks["different_above_cutoff"] == 0
    for call, pair in zip(fit.call_args_list, combinations(range(4), 2), strict=True):
        np.testing.assert_array_equal(call.args[0], np.delete(x, pair, axis=0))


def test_issuance_before_any_return_and_no_test_fitting(monkeypatch: pytest.MonkeyPatch):
    adjustment = Mock()
    fit = Mock(return_value=adjustment)
    capture = Mock(return_value=None)
    model = Mock()
    training = Mock(return_value=model)
    development = Mock()
    monkeypatch.setattr(holdout.original, "train", training)
    monkeypatch.setattr(holdout, "development", development)
    monkeypatch.setattr(holdout.Adjustment, "fit", fit)
    monkeypatch.setattr(holdout, "capture", capture)
    report = holdout.report()
    training.assert_called_once_with()
    development.assert_called_once_with(model)
    fit.assert_called_once_with(development.return_value)
    assert [call.args for call in capture.call_args_list] == [
        (model, adjustment, person, ordinal) for person in data.PEOPLE for ordinal in (1, 2)
    ] + [(model, adjustment, person, ordinal) for ordinal in (3, 4) for person in data.PEOPLE]
    for result in report["runs"]:
        assert result["enrollment_unusable"] == len(data.PEOPLE)
        assert result["enrolled"] == 0
        assert result["genuine_opportunities_including_failed_enrollments"] == 26


@pytest.mark.slow
def test_synthetic_signature_and_restored_signer(monkeypatch: pytest.MonkeyPatch):
    rng = np.random.default_rng(2)
    adjustment = holdout.Adjustment.fit(normalize(rng.normal(size=(16, 4, DIMENSIONS))))
    owner = normalize(rng.normal(size=DIMENSIONS))
    other = normalize(rng.normal(size=DIMENSIONS))
    monkeypatch.setattr(data, "PEOPLE", ("one", "two"))
    monkeypatch.setattr(holdout, "RUNS", 1)
    monkeypatch.setattr(holdout.original, "_capture", lambda _, x: x)
    monkeypatch.setattr(
        data,
        "load",
        lambda person, _: normalize(
            (owner if person == "one" else other) + rng.normal(scale=1e-3, size=DIMENSIONS)
        ),
    )
    model = Mock()
    (gallery,), unusable = holdout.issue(model, adjustment)
    returns = {
        k: [holdout.capture(model, adjustment, person, k) for person in data.PEOPLE]
        for k in (3, 4)
    }
    row = holdout.original.verify(gallery, unusable, returns)
    assert row["enrolled"] == row["verified_both_returns"] == 2
    for visit in row["by_visit_ordinal"].values():
        assert visit["genuine"]["verified"] == visit["genuine"]["attempts"] == 2
        assert visit["different"]["attempts"] == 2
        assert visit["different"]["verified"] == 0


def test_held_out_snapshot_totals():
    result = json.loads(holdout.OUTPUT.with_name("holdout.json").read_text())
    assert result["fixed_helper_cutoff"] == holdout.CUTOFF == 1.2
    assert result["ridge_in_mean_eigenvalues"] == holdout.RIDGE == 3
    assert result["site_development_subjects"] == 16
    assert result["evaluation_subjects"] == 13
    assert len(result["runs"]) == 3
    for run in result["runs"]:
        n = run["enrolled"]
        assert n + run["enrollment_gate_failures"] + run["enrollment_unusable"] == 13
        assert run["genuine_opportunities_including_failed_enrollments"] == 26
        successes = []
        for visit in run["by_visit_ordinal"].values():
            for kind, count in (("genuine", n), ("different", n * 12)):
                assert visit[kind]["attempts"] == count
                assert 0 <= visit[kind]["verified"] <= count - visit[kind]["unusable"]
            successes.append(visit["genuine"]["verified"])
        assert len(successes) == 2
        assert sum(successes) == run["genuine_verified_including_failed_enrollments"]
        assert 0 <= run["verified_both_returns"] <= min(successes)
