"""Cross-condition alignment, subject separation and scoring checks."""

import json
from pathlib import Path

import numpy as np
import pytest
from noha.encoder import DURATIONS, SAMPLE_RATE, WINDOW
from noha.longitudinal import DIMENSIONS, MODES, Mode, features

from data import visits
from ml.eval import longitudinal, permanence
from ml.train import longitudinal as study


def test_windows_are_disjoint_detrended_and_condition_ordered() -> None:
    signals = np.random.default_rng(7).normal(0, 1e-5, (2, 4, 2 * WINDOW))
    a = features(signals[0], "open")
    b = features(signals[1], "closed")
    assert a.shape == b.shape == (2, DIMENSIONS)
    np.testing.assert_allclose(features(signals, "both"), 0.4 * a + 0.6 * b)
    trend = np.linspace(0, 1e-3, signals.shape[-1])
    np.testing.assert_allclose(features(signals[0] + trend, "open"), a, atol=1e-8)
    signals[0, :, WINDOW:] *= 4
    np.testing.assert_allclose(features(signals[0], "open")[0], a[0])
    with pytest.raises(ValueError, match="paired"):
        features(signals[0], "both")
    with pytest.raises(ValueError, match="complete"):
        features(signals[..., :-1], "both")
    signals[0, 1] = signals[0, 0]
    with pytest.raises(ValueError, match="Degenerate"):
        features(signals, "both")
    signals[0, 1] = 0
    with pytest.raises(ValueError, match="Flat"):
        features(signals, "both")


@pytest.mark.parametrize("mode", MODES)
def test_direct_embeddings_reproduce_batch_trials(mode: Mode) -> None:
    rng = np.random.default_rng(29)
    branches = study.fit(rng.normal(size=(8, 2, 15, DIMENSIONS)))
    calibration = rng.normal(size=(6, 2, 15, DIMENSIONS))
    model = study.calibrate(mode, branches, calibration)
    recordings = rng.normal(0, 1e-5, (3, 2, 2, 4, 9600))
    if mode != "both":
        recordings = recordings[:, :, 0]
    matrix = study.extract(recordings, mode)
    gallery = np.stack([model.embed(session) for session in recordings[:, 0]])
    assert gallery.shape == (3, 97)
    np.testing.assert_allclose(np.linalg.norm(gallery, axis=-1), 1)
    for seconds in DURATIONS:
        assert model.threshold(seconds) == study.trials(branches, calibration, seconds).cutoff()
        trials = study.trials(branches, matrix, seconds)
        score = model.embed(recordings[0, 1, ..., : seconds * SAMPLE_RATE]) @ gallery.T
        np.testing.assert_allclose(score[0], trials.genuine[0, 0])
        np.testing.assert_allclose(score[1:], trials.impostor[0, :: 60 // seconds])
    with pytest.raises(ValueError, match="Unsupported"):
        model.threshold(18)
    with pytest.raises(ValueError, match="paired"):
        study.extract(recordings[..., :-1], mode)


def test_training_only_uses_designated_subjects(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []
    rng = np.random.default_rng(3)

    def synthetic(subjects, *, closed=False):
        seen.append((subjects, closed))
        return rng.normal(0, 1e-5, (len(subjects), 2, 4, 9600))

    monkeypatch.setattr(visits, "cohort", synthetic)
    model = study.train("both")
    assert model.mode == "both"
    assert seen == [
        (range(1, 33), False),
        (range(1, 33), True),
        (range(33, 45), False),
        (range(33, 45), True),
    ]


def test_reference_and_denominators_match_old_protocol() -> None:
    report = json.loads(longitudinal.OUTPUT.read_text())
    measurements = report["measurements"]
    reference = json.loads(permanence.OUTPUT.read_text())["measurements"]
    for key, value in reference.items():
        assert measurements[key.replace("permanence_", "visit_metric_open_")] == value
    for mode in MODES:
        for seconds in DURATIONS:
            prefix = f"{mode}_{seconds}s_"
            assert measurements[prefix + "genuine_trials"] == 16 * (60 // seconds)
            assert measurements[prefix + "impostor_trials"] == 240 * (60 // seconds)
            for group in ("genuine", "impostor"):
                assert -1 <= measurements[prefix + group + "_mean_cosine"] <= 1


@pytest.mark.slow
def test_reproduce_on_local_recordings(monkeypatch: pytest.MonkeyPatch) -> None:
    for manifest in (visits.MANIFEST, visits.CLOSED_MANIFEST):
        for row in manifest.read_text().splitlines():
            if not (visits.CACHE / Path(row.split()[1]).name).exists():
                pytest.skip("Local ds004148 recordings missing")
    monkeypatch.setattr(visits, "fetch", lambda *_: pytest.fail("Invalid local recording"))
    assert longitudinal.report() == json.loads(longitudinal.OUTPUT.read_text())
