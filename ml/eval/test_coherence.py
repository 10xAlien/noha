"""Multitaper shape, channel ordering and train/calibration/test partition invariants."""

import json

import numpy as np
import pytest
from noha.coherence import DIMENSIONS, WIDTHS, features
from noha.crossday import reading
from noha.encoder import WINDOW

from ml.eval import coherence as experiment
from ml.train import coherence


def sample(count=2):
    return np.random.default_rng(782).normal(scale=1e-5, size=(2, 4, WINDOW * count))


def test_epoch_isolation_and_uniform_gain():
    wave = sample()
    for width, full, single, amplified in zip(
        WIDTHS, features(wave), features(wave[..., :WINDOW]), features(wave * 4), strict=True
    ):
        assert full.shape == (2, 2, width)
        np.testing.assert_allclose(full[:, :1], single, atol=1e-11)
        np.testing.assert_allclose(full, amplified, atol=1e-11)


def test_signed_lag_and_unsigned_real_coherency():
    wave = sample()
    _, real, lag = features(wave)
    _, reversed_real, reversed_lag = features(wave[:, [1, 0, 2, 3]])
    # The first of six unique pairs reverses order within each frequency component.
    np.testing.assert_allclose(real[..., ::6], reversed_real[..., ::6], atol=1e-11)
    assert np.max(np.abs(lag)) > 0
    np.testing.assert_allclose(lag[..., ::6], -reversed_lag[..., ::6], atol=1e-11)


def test_malformed_and_dependent_signals_fail():
    wave = sample()
    duplicate = wave.copy()
    duplicate[:, 1] = duplicate[:, 0]
    for invalid in (
        wave[0],
        wave[:, :2],
        wave[..., :-1],
        wave[..., :0],
        np.zeros_like(wave),
        duplicate,
        wave * 1e8,
        wave * np.nan,
    ):
        with pytest.raises(ValueError):
            features(invalid)


def test_training_rows_only_and_branch_weights():
    pairs = np.random.default_rng(921).normal(scale=7e-6, size=(4, 2, 2, 4, 15 * WINDOW))
    features_all = coherence.extract(pairs)
    test = pairs[-1, 0]
    vector = reading(features_all.fit(slice(0, 3)), test)
    assert vector.shape == (DIMENSIONS,)
    assert np.linalg.norm(vector) == pytest.approx(1.0)
    start = 0
    for width, weight in ((291, 0.30), (240, 0.30), (144, 0.20), (144, 0.20)):
        assert np.sum(vector[start : start + width] ** 2) == pytest.approx(weight)
        start += width
    for array in vars(features_all).values():
        array[-1] = np.nan
    np.testing.assert_allclose(features_all.fit(slice(0, 3)).embed(test), vector, atol=1e-12)
    with pytest.raises(ValueError):
        features_all.fit(slice(None))


def test_enroll_before_all_return_readings(monkeypatch):
    calls = []
    model = object()
    monkeypatch.setattr(experiment, "load_mixed", lambda: model)

    def issue(m, cutoff, runs):
        assert m is model and cutoff == 0.9068587397714426 and runs == 3
        calls.append("issued")
        return [None] * runs

    def capture(m, person, session, minute):
        assert m is model and calls == ["issued"]
        assert session == 3 and person in range(45, 61)
        return minute

    def verify(gallery, probes):
        assert probes == {minute: [minute] * 16 for minute in range(1, 6)}
        return {}

    monkeypatch.setattr(experiment.sealed, "issue", issue)
    monkeypatch.setattr(experiment.crossday, "capture", capture)
    monkeypatch.setattr(experiment.sealed, "verify", verify)
    assert experiment.report()["runs"] == [{}, {}, {}]


def test_frozen_result_accounting():
    report = json.loads(experiment.OUTPUT.with_name("coherence.json").read_text())
    assert report["calibration"]["cutoff"] == experiment.CUTOFF
    assert (
        report["calibration"]["accepted"] / report["calibration"]["comparisons"]
        <= experiment.TARGET
    )
    for run in report["runs"]:
        assert run["enrolled"] + run["enrollment_failures"] == report["evaluation_subjects"]
        assert set(run["by_minute"]) == set("12345")
        for row in run["by_minute"].values():
            for prefix, n in [("genuine", 15), ("different", 225)]:
                assert row[prefix + "_attempts"] == n
                assert row[prefix + "_verified"] + row[prefix + "_unusable"] <= n


def test_mixed_runtime_matches_independent_fusion():
    from noha.mixed import MixedEncoder

    from ml.train import phase

    visits = np.random.default_rng(3532).normal(scale=8e-6, size=(4, 2, 2, 4, WINDOW * 15))
    train = visits[:3]
    held = visits[3, 1]
    first = phase.extract(train).fit(slice(None))
    second = coherence.extract(train).fit(slice(None))
    model = MixedEncoder(first, second.coherence, second.lag)
    independent = experiment.combine(first.embed(held), second.embed(held), mixed=True)
    np.testing.assert_allclose(model.embed(held), independent, rtol=1e-13, atol=1e-13)


def test_mixed_and_comparator_results_are_consistent():
    models = json.loads(experiment.OUTPUT.with_name("coherence-comparisons.json").read_text())
    models["mixed"] = json.loads(experiment.OUTPUT.with_name("mixed.json").read_text())
    models["coherence"] = json.loads(experiment.OUTPUT.with_name("coherence.json").read_text())
    assert models.keys() == experiment.CUTOFFS.keys()
    for name, report in models.items():
        calibration = report["calibration"]
        assert calibration["cutoff"] == experiment.CUTOFFS[name]
        assert calibration["draws"] == 5
        assert calibration["comparisons"] == (1265 if name in experiment.STRICT else 660)
        assert len(report["runs"]) == 3
        for run in report["runs"]:
            assert run["enrolled"] == 15 and run["enrollment_failures"] == 1
            trials = list(run["by_minute"].values())
            assert sum(r["genuine_unusable"] for r in trials) == 1
            assert sum(r["different_unusable"] for r in trials) == 14
            assert sum(r["genuine_attempts"] for r in trials) == 75
            assert sum(r["different_attempts"] for r in trials) == 1125
            if name == "mixed":
                assert all(r["different_verified"] == 0 for r in trials)
                assert sum(r["genuine_verified"] for r in trials) in (51, 52)
                assert run["verified_every_reading"] == 8
                assert run["verified_both_final_readings"] == 10
