"""Synthetic checks on epoch locality, normalization and experiment separation."""

import numpy as np
import pytest
from noha.crossday import reading
from noha.encoder import WINDOW

from ml.eval import phase as experiment
from ml.train import phase


def samples(n=15):
    return np.random.default_rng(643).normal(scale=8e-6, size=(2, 4, WINDOW * n))


def test_each_band_is_local_and_gain_invariant():
    pair = samples(2)
    for original, scaled, first in zip(
        phase.spectra(pair),
        phase.spectra(4 * pair),
        phase.spectra(pair[:, :, :WINDOW]),
        strict=True,
    ):
        np.testing.assert_allclose(original, scaled, atol=1e-12)
        np.testing.assert_allclose(original[:, :1], first, atol=1e-12)
    assert phase.spectra(pair)[0].shape == (2, 2, 240)
    assert phase.spectra(pair)[1].shape == (2, 2, 144)


def test_interchanging_channels_reverses_phase_sign():
    pair = samples(1)
    _, original = phase.spectra(pair)
    _, swapped = phase.spectra(pair[:, [1, 0, 2, 3]])
    np.testing.assert_allclose(original[:, :, :24], -swapped[:, :, :24], atol=1e-12)
    assert np.max(np.abs(original)) <= 1


def test_reject_invalid_spectra():
    pair = samples()
    for x in (pair[0], pair[:, :, :-1], pair[:, :, :0], pair * 1000000, np.zeros_like(pair)):
        with pytest.raises(ValueError):
            phase.spectra(x)
    pair[:, 1] = pair[:, 0]
    with pytest.raises(ValueError):
        phase.spectra(pair)
    pair[0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        phase.spectra(pair)


def test_only_training_rows_contribute_to_transform():
    rng = np.random.default_rng(981)
    pairs = rng.normal(scale=9e-6, size=(3, 2, 2, 4, WINDOW * 15))
    cohort = phase.extract(pairs)
    model = cohort.fit(slice(0, 2))
    x = reading(model, pairs[2, 0])
    assert x.shape == (1059,) and np.linalg.norm(x) == pytest.approx(1)
    start = 0
    for size, weight in [(291, 0.60), (240, 0.08), (240, 0.12), (144, 0.08), (144, 0.12)]:
        assert np.sum(x[start : start + size] ** 2) == pytest.approx(weight)
        start += size
    for part in (cohort.paired, cohort.phase, cohort.shape):
        part[2] = np.nan
    np.testing.assert_allclose(cohort.fit(slice(0, 2)).embed(pairs[2, 0]), x, atol=1e-12)
    with pytest.raises(ValueError):
        cohort.fit(slice(None))


def test_frozen_credential_issued_before_probes(monkeypatch):
    calls = []
    model = object()
    monkeypatch.setattr(experiment.phase, "train", lambda: model)

    def issue(m, cutoff, runs):
        assert m is model and cutoff == 0.8375191198884061 and runs == 3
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
    assert len(experiment.report()["runs"]) == 3
    monkeypatch.setattr(experiment, "TRAIN", range(1, 34))
    with pytest.raises(ValueError):
        experiment.report()
