"""Protect the distinction between transfer and fitting on the new dataset."""

import json
from pathlib import Path

import numpy as np
import pytest
from noha.encoder import DURATIONS, Encoder

from data import visits
from ml.eval import visits as experiment


def test_transfer_keeps_original_thresholds() -> None:
    model = Encoder.load()
    x = np.broadcast_to(np.eye(3)[:, None, None, :], (3, 2, 15, 3))
    thresholds = experiment.calibrate(
        dict.fromkeys(("reference", "transfer", "refit"), x), model
    )
    for seconds in DURATIONS:
        assert thresholds["transfer", seconds] == model.threshold(seconds)
        assert thresholds["reference", seconds] == thresholds["refit", seconds]
        assert thresholds["refit", seconds] < 1e-6


def test_split_before_opening_recordings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(experiment, "CALIBRATION", range(32, 45))
    with pytest.raises(ValueError, match="disjoint"):
        experiment.report()


@pytest.mark.slow
def test_reproduce_visits_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    if not visits.MANIFEST.exists():
        pytest.skip("Cross-visit checksum manifest unavailable")
    for row in visits.MANIFEST.read_text().splitlines():
        if not (visits.CACHE / Path(row.split()[1]).name).exists():
            pytest.skip("Run the cross-visit evaluation to populate the local cache")
    monkeypatch.setattr(visits, "fetch", lambda *_: pytest.fail("Missing or corrupt input"))
    assert experiment.report() == json.loads(experiment.OUTPUT.read_text())
