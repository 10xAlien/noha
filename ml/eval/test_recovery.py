"""Validate paired recovery accounting without downloading participant recordings."""

import json
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import Encoder, Matrix
from noha.vault.gate import Credential

from ml.eval import recovery


def _recordings() -> Matrix:
    # Identical complete windows make the encoder output stable across all durations.
    window = np.random.default_rng(17).normal(0, 10e-6, (4, 640))
    return np.tile(window, (2, 2, 1, 15))


def test_paired_outcomes_include_unavailable_probes() -> None:
    counts = recovery.Counts()
    assert "combined_rate" not in counts.summary()
    counts.add(True, True)
    counts.add(True, False)
    counts.add(False, True)
    counts.add(False, False)
    counts.add(False, None)
    assert counts.summary() == {
        "trials": 5,
        "sign_attempts": 4,
        "matched": 2,
        "recovered": 2,
        "combined": 1,
        "match_rate": 0.4,
        "recovery_rate": 0.4,
        "combined_rate": 0.2,
    }


def test_reject_incomplete_pairs_and_count_bad_enrollments() -> None:
    model = Encoder.load()
    x = _recordings()
    with pytest.raises(ValueError, match="complete pairs"):
        recovery.evaluate(model, x[..., :-1])
    x[0, 0] = 0
    x[1, 0] = x[1, 0, 0]  # Duplicate channels make the spectral covariance singular.
    result = recovery.evaluate(model, x)
    assert result["enrollment_failures"] == 2
    assert result["enrollment_quality_failures"] == 1
    assert result["enrollment_embedding_failures"] == 1
    assert result["genuine_trials"] == result["impostor_trials"] == 0


def test_no_retries_and_no_silent_enrollment_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    enroll = Mock(side_effect=ValueError("Insufficient reliable bits"))
    monkeypatch.setattr(Credential, "enroll", enroll)
    model = Encoder.load()
    result = recovery.evaluate(model, _recordings())
    assert result["enrollment_gate_failures"] == enroll.call_count == 2
    assert result["enrolled"] == 0
    enroll.side_effect = ValueError("Unexpected error")
    with pytest.raises(ValueError, match="Unexpected error"):
        recovery.evaluate(model, _recordings())


@pytest.mark.slow
def test_real_gate_and_matcher_on_control_recordings() -> None:
    x = _recordings()
    x[1, 0] = 0  # Its own enrollment fails, but its probes are still evaluated.
    x[1, 1, :, :3200] = 0  # Flat probes cannot produce an embedding.
    x[1, 1, :, 3200:6400] += 1.5e-3  # DC offset fails QC but is removed in the encoder.
    result = recovery.evaluate(Encoder.load(), x)
    assert result["enrolled"] == 1
    assert result["genuine_trials"] == result["genuine_combined"] == 3
    assert result["impostor_trials"] == 3
    assert result["impostor_sign_attempts"] == result["impostor_recovered"] == 2
    assert result["impostor_matched"] == result["impostor_combined"] == 1


@pytest.mark.parametrize("dataset", ["eegmmidb", "ds004148"])
def test_published_results_are_consistent(dataset: str) -> None:
    report = json.loads(recovery.OUTPUT.read_text())
    assert report["mode"] == "replay"
    assert report["blocks_per_recording"] == recovery.BLOCKS == 3
    measurements: dict[str, float] = report["measurements"]
    row = {k.removeprefix(dataset + "_"): v for k, v in measurements.items()}
    assert row["enrollment_attempts"] == row["enrolled"] + row["enrollment_failures"] == 16
    assert row["enrollment_failures"] == sum(
        row[f"enrollment_{reason}_failures"] for reason in ("quality", "embedding", "gate")
    )
    for group, claimants in (("genuine", 1), ("impostor", 15)):
        n = row[f"{group}_trials"]
        assert n == row["enrolled"] * claimants * recovery.BLOCKS
        assert row[f"{group}_recovered"] <= row[f"{group}_sign_attempts"] <= n
        for count, outcome in (
            ("matched", "match"),
            ("recovered", "recovery"),
            ("combined", "combined"),
        ):
            hits = row[f"{group}_{count}"]
            assert 0 <= row[f"{group}_combined"] <= hits <= n
            assert row[f"{group}_{outcome}_rate"] == round(hits / n, 6)
