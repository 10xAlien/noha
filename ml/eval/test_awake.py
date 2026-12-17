"""The sustained-screen experiment cannot bypass the boundary or signal checks."""

import json
from hashlib import sha256

import numpy as np
import pytest
from noha.alertness import WEARABLE, WakeModel

from data import boas, sleep_cassette, universe, universe_wild
from ml.eval import awake


def test_candidate_requires_clean_readings_and_both_boundary_decisions():
    margins = np.full(26, 8.0)
    valid = np.ones(11, dtype=bool)
    assert awake.decision(margins, valid, 7.0)["strict"].item()
    margins[3] = 5.0
    result = awake.decision(margins, valid, 7.0)
    assert not result["strict"].item() and result["sustained"].item()
    for index in (0, 10, 15, 25):
        edited = margins.copy()
        edited[index] = 6.9
        assert not awake.decision(edited, valid, 7.0)["sustained"].item()
    for value in (3.999, np.nan, np.inf):
        edited = margins.copy()
        edited[23] = value
        assert not awake.decision(edited, valid, 7.0)["sustained"].item()
    edited = margins.copy()
    edited[16:25] = 5.0
    assert not awake.decision(edited, valid, 7.0)["sustained"].item()
    valid[4] = False
    assert not awake.decision(margins, valid, 7.0)["sustained"].item()


def test_rolling_windows_do_not_consume_later_signal():
    margins = np.full(27, 8.0)
    valid = np.ones(12, dtype=bool)
    valid[-1] = False
    result = awake.decision(margins, valid, 7.0)
    for row in result.values():
        assert row.tolist() == [True, False]
    with pytest.raises(ValueError):
        awake.decision(margins[:-2], valid[:-2], 7.0)
    with pytest.raises(ValueError):
        awake.decision(margins, valid, 3.99)


def test_score_grid_ignores_unknown_labels_and_counts_transitions(monkeypatch):
    data = np.zeros((5, 2, 4800))
    labels = np.array([-1, 0, 0, 0, 1])

    def accept(samples, *_):
        return {"strict": np.ones((samples.shape[1] - 12800) // 320 + 1, dtype=bool)}

    monkeypatch.setattr(awake, "screen", accept)
    result = awake.scored(data, labels, 160, WakeModel.load())
    # 36 starts. A first unscored epoch blocks starts at 0–28 s. The final
    # 15 starts advance into N1 before or during the 20-second review.
    assert result["unscored"] == 15
    assert result["wake"] == {"total": 6, "strict": 6}
    assert result["nonwake"] == {"total": 15, "strict": 15}


def test_quality_veto_spans_gaps_and_detects_flatlines_at_epoch_boundaries():
    data = np.random.default_rng(4).normal(0, 5e-6, (4, 80 * 160))
    assert awake._contact(data).all()
    data[1, 4792:4809] = 0
    assert not awake._contact(data).all()


def test_domain_alignment_cannot_override_raw_disagreement(monkeypatch):
    model = WakeModel.load()
    data = np.random.default_rng(81).normal(0, 7e-6, (4, 80 * 160))
    raw = np.full(26, 9.0)
    raw[7] = -1
    adjusted = np.full(26, 9.0)
    scores = iter([raw, adjusted])
    monkeypatch.setattr(awake, "_scores", lambda *_: (next(scores), np.ones(26, dtype=bool)))
    result = awake.screen(data, model, np.zeros_like(model.mean))
    assert result["quality"].item() and not result["aligned"].item()


def test_guarded_alignment_requires_sustained_raw_support(monkeypatch):
    model = WakeModel.load()
    data = np.random.default_rng(83).normal(0, 7e-6, (4, 80 * 160))
    raw = np.full(26, 5.0)
    adjusted = np.full(26, 9.0)
    scores = iter([raw, adjusted])
    monkeypatch.setattr(awake, "_scores", lambda *_: (next(scores), np.ones(26, dtype=bool)))
    result = awake.screen(data, model, np.zeros_like(model.mean))
    assert result["aligned"].item() and not result["aligned_guarded"].item()


@pytest.mark.slow
def test_strict_rolling_evaluation_matches_the_live_gate_on_scored_windows():
    if not all(
        (boas.CACHE / name).is_file() for name in boas.HASHES if name.startswith("sub-8_")
    ):
        pytest.skip("Local BOAS calibration fixture is absent")
    frontal, _ = boas.load(8)
    data = frontal[:40].transpose(1, 0, 2).reshape(2, -1)
    rng = np.random.default_rng(36)
    data = np.vstack((data, rng.normal(0, 5e-6, size=data.shape)))
    model = WakeModel.load()
    result = awake.screen(data, model)
    assert result["strict"].any() and not result["strict"].all()
    decisions = [
        model.gate(data[:, i - 9600 : i]) == "awake"
        for i in range(9600, data.shape[1] + 1, 320)
    ]
    expected = np.lib.stride_tricks.sliding_window_view(decisions, 11).all(axis=1)
    np.testing.assert_array_equal(result["strict"], expected)


def test_rolling_report_pins_model_and_caches():
    report = json.loads(awake.REPORT.read_text())
    for key, path in (
        ("model", WEARABLE),
        ("boas", boas.MANIFEST),
        ("sleep_cassette", sleep_cassette.MANIFEST),
        ("universe", universe.MANIFEST),
        ("universe_wild", universe_wild.MANIFEST),
    ):
        assert report[key + "_sha256"] == sha256(path.read_bytes()).hexdigest()
    assert report["endpoint_margin"] == WakeModel.load().margin
    assert report["interior_floor"] == awake.FLOOR
    assert report["alignment_fraction"] == awake.SHIFT_FRACTION
    for key in ("boas_8_calibration", "sleep_edf_43_transfer"):
        scores = report[key]["nonwake"]
        assert scores["strict"] == scores["sustained"] == scores["aligned_guarded"] == 0
    assert report["sleep_edf_43_transfer"]["nonwake"]["aligned"] > 0
