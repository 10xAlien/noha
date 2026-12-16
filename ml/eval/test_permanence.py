"""Checks for the exploratory cross-visit research protocol."""

import json
from pathlib import Path

import numpy as np
import pytest
from noha.encoder import WINDOW
from noha.permanence import FEATURES, features

from data import visits
from ml.eval import permanence
from ml.train.permanence import fit


def test_detrending_and_window_independence() -> None:
    x = np.random.default_rng(12).normal(0, 1e-5, (4, 2 * WINDOW))
    trend = np.linspace(0, 0.002, x.shape[-1])
    original = features(x)
    assert original.shape == (2, FEATURES)
    np.testing.assert_allclose(features(x + trend), original, atol=1e-8)
    x[:, WINDOW:] *= 5
    np.testing.assert_allclose(features(x)[0], original[0])


def test_robust_scaling_and_clipping() -> None:
    rng = np.random.default_rng(0)
    data = rng.normal(size=(24, 2, 15, FEATURES))
    model = fit(data)
    x = data[0, 1]
    np.testing.assert_allclose(np.linalg.norm(model.project(x), axis=-1), 1)
    np.testing.assert_allclose(model.project(x + 100), model.project(x + 1000))
    np.testing.assert_allclose(model.project(x), fit(data[::-1]).project(x), atol=1e-8)
    with pytest.raises(ValueError, match="complete visits"):
        fit(data[:, :1])
    with pytest.raises(ValueError, match="Nonfinite"):
        fit(data * np.nan)


def test_rotation_visits_every_probe_once(monkeypatch: pytest.MonkeyPatch) -> None:
    tested = []

    def record(train, calibration, test, *, intervals):
        assert (len(train), len(calibration), len(test)) == (36, 12, 12)
        assert sorted([*train, *calibration, *test]) == list(range(60))
        tested.extend(test)
        return {"rate": 0.1}

    monkeypatch.setattr(permanence, "compare", record)
    assert permanence.rotation(np.arange(60)) == {"rate": 0.1}
    assert sorted(tested) == list(range(60))


@pytest.mark.slow
def test_reproduce_permanence_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    for row in visits.MANIFEST.read_text().splitlines():
        if not (visits.CACHE / Path(row.split()[1]).name).exists():
            pytest.skip("Run the cross-visit evaluation to populate the local cache")
    monkeypatch.setattr(visits, "fetch", lambda *_: pytest.fail("Missing or corrupt input"))
    assert permanence.report() == json.loads(permanence.OUTPUT.read_text())
