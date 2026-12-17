"""Checks for cross-fitted EEG weights and the five-reading signature benchmark."""

import json
from secrets import token_bytes

import numpy as np
import pytest
from noha.crossday import reading
from noha.encoder import WINDOW, normalize
from noha.margin import CUTOFF, WEIGHTS, MarginEncoder, directions
from noha.mixed import DIMENSIONS
from noha.recordings import load_mixed
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from ml.eval import margin
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local
from ml.train.margin import PRIOR, fit


def test_weighted_cosines_and_mixed_order():
    pair = np.random.default_rng(108).normal(scale=6e-6, size=(2, 2, 4, 15 * WINDOW))
    model = MarginEncoder(load_mixed())
    base = np.stack([reading(model.base, x) for x in pair])
    vectors = np.stack([reading(model, x) for x in pair])
    assert vectors.shape == (2, DIMENSIONS)
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1)
    assert sum(WEIGHTS) == pytest.approx(1)
    assert min(WEIGHTS) > 0
    # Independently slice mixed-v1 in its original, interleaved joint order.
    parts = np.split(base, [80, 97, 177, 194, 274, 291, 363, 435, 507, 579, 819, 1059, 1203], 1)
    order = (0, 2, 4, 1, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13)
    cosines = np.array([normalize(parts[i])[0] @ normalize(parts[i])[1] for i in order])
    assert PRIOR @ cosines == pytest.approx(base[0] @ base[1])
    assert WEIGHTS @ cosines == pytest.approx(vectors[0] @ vectors[1])
    for source, actual in zip(order, directions(base), strict=True):
        np.testing.assert_allclose(actual, normalize(parts[source]))


def test_quality_and_invalid_branches_fail_closed():
    model = MarginEncoder(load_mixed())
    wave = np.random.default_rng(27).normal(scale=8e-6, size=(2, 4, 15 * WINDOW))
    wave[1, 1, : 5 * WINDOW] = 0
    np.testing.assert_allclose(reading(model, wave), model.embed(wave[..., 5 * WINDOW :]))
    wave[0, 0, -WINDOW:] = 0
    with pytest.raises(ValueError, match="usable"):
        reading(model, wave)
    for invalid in (np.ones(DIMENSIONS - 1), np.zeros(DIMENSIONS), np.full(DIMENSIONS, np.nan)):
        with pytest.raises(ValueError):
            directions(invalid)


def test_synthetic_record_round_trip_under_another_device():
    # A near-identical signal checks the plumbing without any dataset access.
    rng = np.random.default_rng(307)
    signal = rng.normal(scale=8e-6, size=(2, 4, 15 * WINDOW))
    model = MarginEncoder(load_mixed())
    samples = np.stack(
        [reading(model, signal + rng.normal(scale=1e-8, size=signal.shape)) for _ in range(3)]
    )
    device = token_bytes(32)
    record = Credential.enroll(samples[:2], device, profile=DayProfile(CUTOFF))
    restored = Local(device, record.commitment, record.sealed).restore()
    assert restored.reopen().day_profile(restored.device) == DayProfile(CUTOFF)
    assert recover_probe(restored.reopen(), restored.device, samples[2])
    assert not recover_probe(restored.reopen(), device, samples[2])
    assert not recover_probe(restored.reopen(), restored.device, -samples[2])


def test_margin_prefers_reliable_development_features():
    scores = np.zeros((14, 8, 4, 8, 8))
    scores[0] = 0.75 * np.eye(8)
    weights = fit(scores)
    assert weights.sum() == pytest.approx(1)
    assert weights.min() >= 0
    assert weights[0] > PRIOR[0]
    with pytest.raises(ValueError, match="cosines"):
        fit(scores[:, :7])
    scores[0, 0, 0, 0, 0] = np.nan
    with pytest.raises(ValueError, match="cosines"):
        fit(scores)


def test_issue_before_loading_single_readings(monkeypatch):
    issued = []
    captures = []

    def issue(model, cutoff, runs):
        assert isinstance(model, MarginEncoder)
        assert cutoff == CUTOFF and runs == 3 and not captures
        issued.append(model)
        return [None] * runs

    def capture(model, person, session, minute):
        assert issued == [model] and session == 3
        captures.append((person, minute))
        return minute

    def verify(gallery, probes):
        assert probes == {m: [m] * 16 for m in range(1, 6)}
        return {}

    monkeypatch.setattr(margin.sealed, "issue", issue)
    monkeypatch.setattr(margin.crossday, "capture", capture)
    monkeypatch.setattr(margin.sealed, "verify", verify)
    assert margin.report()["runs"] == [{}, {}, {}]
    assert captures == [(p, m) for m in range(1, 6) for p in range(45, 61)]


def test_frozen_margin_runs():
    report = json.loads(margin.OUTPUT.with_name("margin.json").read_text())
    assert report["model"] == "MarginEncoder"
    assert report["calibration"] == {
        "cutoff": CUTOFF,
        "accepted": 6,
        "draws": 5,
        "comparisons": 660,
    }
    for run, owner in zip(report["runs"], [57, 57, 58], strict=True):
        assert run["enrolled"] == 15 and run["enrollment_failures"] == 1
        assert run["verified_every_reading"] == 9
        assert run["verified_both_final_readings"] == 11
        assert set(run["by_minute"]) == set("12345")
        rows = list(run["by_minute"].values())
        assert sum(row["genuine_verified"] for row in rows) == owner
        assert sum(row["genuine_unusable"] for row in rows) == 1
        assert sum(row["different_unusable"] for row in rows) == 14
        assert all(row["different_verified"] == 0 for row in rows)
        assert all(
            row["genuine_attempts"] == 15 and row["different_attempts"] == 225 for row in rows
        )
