"""Only synthetic signals are needed to validate the shipped encoder."""

import json
from pathlib import Path

import numpy as np
import pytest
from noha.encoder import DIMENSIONS, DURATIONS, MODEL, WINDOW, Encoder, spectral_features


def test_embedding_is_local_to_each_window() -> None:
    model = Encoder.load()
    samples = np.random.default_rng(9).normal(size=(4, WINDOW * 3 + 40)) * 1e-5
    rows = model.encode(samples)
    assert rows.shape == (3, DIMENSIONS)
    np.testing.assert_allclose(np.linalg.norm(rows, axis=1), 1)
    pooled = rows.mean(axis=0)
    np.testing.assert_allclose(model.embed(samples), pooled / np.linalg.norm(pooled))
    samples[:, WINDOW:] *= 2
    np.testing.assert_allclose(model.embed(samples[:, :WINDOW]), rows[0])
    np.testing.assert_allclose(model.encode(samples)[0], rows[0])
    assert all(0 < model.threshold(seconds) <= 1 for seconds in DURATIONS)
    with pytest.raises(ValueError, match="duration"):
        model.threshold(7)


def test_invalid_or_degenerate_signals_fail_closed() -> None:
    x = np.random.default_rng(1).normal(size=(4, WINDOW)) * 1e-5
    for bad in [x[:3], x[:, :-1], x * np.nan, x * 1e8, np.zeros_like(x)]:
        with pytest.raises(ValueError):
            spectral_features(bad)
    x[3] = x[2]
    with pytest.raises(ValueError, match="Degenerate"):
        spectral_features(x)


def test_incompatible_model_rejected(tmp_path: Path) -> None:
    record = json.loads(MODEL.read_text())
    path = tmp_path / "metric.json"
    for field, value in [
        ("version", "other"),
        ("thresholds", {}),
        ("projection", []),
        ("center", [float("nan")]),
    ]:
        path.write_text(json.dumps({**record, field: value}))
        with pytest.raises(ValueError):
            Encoder.load(path)
