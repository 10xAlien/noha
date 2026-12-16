"""The offline cross-month adapter must preserve the existing model and gate protocol."""

import json

import numpy as np
import pytest
from noha.encoder import DURATIONS, SAMPLE_RATE, normalize
from noha.permanence import FEATURES, features

from ml.eval import baseline, recovery, visit_recovery
from ml.eval.visits import _windows
from ml.train.permanence import fit


def test_cross_month_adapter_preserves_features_and_cutoffs() -> None:
    rng = np.random.default_rng(104)
    metric = fit(rng.normal(size=(8, 2, 15, FEATURES)))
    calibration = rng.normal(0, 12e-6, (5, 2, 4, 9600))
    adapter = visit_recovery.calibrate(metric, calibration)
    projected = metric.project(_windows(calibration, features))
    for duration in DURATIONS:
        n = duration // 4
        assert adapter.threshold(duration) == baseline.trials(projected, n).cutoff()
        expected = normalize(projected[0, 1, :n].mean(axis=0))
        actual = adapter.embed(calibration[0, 1, :, : duration * SAMPLE_RATE])
        np.testing.assert_allclose(actual, expected)
        np.testing.assert_allclose(np.linalg.norm(actual), 1)
    with pytest.raises(ValueError, match="Unsupported"):
        adapter.threshold(18)
    with pytest.raises(ValueError, match="Flat"):
        adapter.embed(np.zeros((4, 3200)))


@pytest.mark.slow
def test_visit_projection_signs_synthetic_control() -> None:
    rng = np.random.default_rng(33)
    metric = fit(rng.normal(size=(8, 2, 15, FEATURES)))
    model = visit_recovery.VisitEncoder(metric, {12: 0.95, 20: 0.95})
    # Repeat a two-second control so the 18-second hop sees the same pattern.
    control = np.tile(rng.normal(0, 10e-6, (4, 320)), (2, 2, 1, 30))
    control[1] = 0
    results = recovery.evaluate(model, control)
    assert results["enrolled"] == results["enrollment_quality_failures"] == 1
    assert results["genuine_combined"] == results["genuine_trials"] == 3
    assert results["impostor_trials"] == 3
    assert results["impostor_sign_attempts"] == results["impostor_combined"] == 0


def test_report_keeps_probe_and_enrollment_denominators() -> None:
    report = json.loads(visit_recovery.OUTPUT.read_text())
    assert report["model"] == "VisitMetric"
    assert report["training_subjects"] == 32
    assert report["calibration_subjects"] == 12
    assert report["held_out_subjects"] == 16
    assert report["blocks_per_recording"] == recovery.BLOCKS == 3
    row = report["measurements"]
    assert row["enrollment_attempts"] == row["enrolled"] + row["enrollment_failures"] == 16
    assert row["enrollment_failures"] == sum(
        row[f"enrollment_{failure}_failures"] for failure in ("quality", "embedding", "gate")
    )
    for group, claimants in (("genuine", 1), ("impostor", 15)):
        trials = row[f"{group}_trials"]
        assert trials == row["enrolled"] * recovery.BLOCKS * claimants
        assert row[f"{group}_recovered"] <= row[f"{group}_sign_attempts"] <= trials
        for count, rate in (
            ("matched", "match"),
            ("recovered", "recovery"),
            ("combined", "combined"),
        ):
            successes = row[f"{group}_{count}"]
            assert 0 <= row[f"{group}_combined"] <= successes <= trials
            if trials:
                assert row[f"{group}_{rate}_rate"] == round(successes / trials, 6)
            else:
                assert f"{group}_{rate}_rate" not in row
