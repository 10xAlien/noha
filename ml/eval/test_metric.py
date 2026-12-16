"""Check training and comparison without sharing test identities or exporting scores."""

import json
from pathlib import Path

import numpy as np
import pytest
from noha.encoder import FEATURES, Encoder

from data.eegmmidb import CACHE
from ml.eval import baseline, metric
from ml.train import metric as training


def test_projection_depends_on_pairing() -> None:
    rng = np.random.default_rng(99)
    centers = rng.normal(size=(32, 1, 1, FEATURES))
    x = centers + rng.normal(size=(32, 2, 15, FEATURES))
    _, projection = training.fit(x)
    np.testing.assert_allclose(training.fit(x[::-1])[1], projection, atol=1e-8)
    x[:, 1] = x[::-1, 1].copy()
    assert not np.allclose(training.fit(x)[1], projection)
    with pytest.raises(ValueError):
        training.fit(np.zeros_like(x))


def test_identity_split_check_precedes_loading(monkeypatch: pytest.MonkeyPatch) -> None:
    model = Encoder.load()
    for a, b in [(range(20, 30), range(50, 70)), (range(50, 60), range(55, 65))]:
        with pytest.raises(ValueError, match="Overlapping"):
            metric.compare(model, a, b)
    monkeypatch.setattr(training, "TRAIN", range(1, 40))
    with pytest.raises(ValueError, match="Overlapping"):
        training.train()


def test_summary_keeps_subject_blocks_together() -> None:
    pos = np.array([[0.9, 0.8], [0.2, 0.3]])
    neg = np.array([[0.1, 0.1], [0.7, 0.9]])
    draws = np.array([[0, 0], [1, 1]] * 50)
    row = metric.summarize(baseline.Trials(pos, neg), 0.5, draws)
    assert row["far"] == row["frr"] == 0.5
    assert row["far_low"] == row["frr_low"] == 0
    assert row["far_high"] == row["frr_high"] == 1


def test_reference_reproduces_historical_pilot() -> None:
    old = json.loads(baseline.OUTPUT.read_text())["measurements"]
    pilot = json.loads(metric.OUTPUT.read_text())["historical_pilot"]
    for key, value in old.items():
        if not key.endswith(("_high", "_low")):
            assert pilot[key.replace("baseline_", "reference_")] == value


@pytest.mark.slow
def test_reproduce_frozen_evaluation(tmp_path: Path) -> None:
    if not all(
        (CACHE / f"S{subject:03}R{run:02}.edf").is_file()
        for subject in range(3, 75)
        for run in (1, 2)
    ):
        pytest.skip("Run make train and make eval to populate the public EEG cache")
    model = training.train(tmp_path / "retrained.json")
    shipped = Encoder.load()
    np.testing.assert_allclose(model.projection, shipped.projection, atol=1e-8)
    np.testing.assert_allclose(model.center, shipped.center, atol=1e-8)
    assert model.thresholds == pytest.approx(shipped.thresholds, abs=1e-8)
    assert metric.report() == json.loads(metric.OUTPUT.read_text())
