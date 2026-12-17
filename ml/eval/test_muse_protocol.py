"""Protocol and coverage checks independent of the public archive."""

import json
from dataclasses import replace

import numpy as np
import pytest
from noha.muse import MIN_CLEAN, WIDTH, MuseEncoder, features

from ml.eval import muse


def test_pinned_protocol():
    assert muse.protocol() == json.loads(muse.LOCK.read_text())
    assert max(muse.protocol()["development"]) < min(muse.RETURNS)
    assert muse.RUNS == 5


def eeg(seed):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(MIN_CLEAN, 4, 1024)) * 15e-6


def test_projection_uses_signal_and_shared_statistics():
    rows = [(eeg(i), eeg(i + 4)) for i in range(4)]
    model = MuseEncoder.fit(rows)
    swapped = MuseEncoder.fit(rows[::-1])
    readings = (eeg(12), eeg(15))
    sessions = model.enroll(readings)
    assert sessions.shape == (2, WIDTH)
    assert not np.allclose(sessions[0], sessions[1])
    np.testing.assert_allclose(np.linalg.norm(sessions, axis=1), 1)
    np.testing.assert_allclose(swapped.enroll(readings), sessions, atol=1e-10)
    consistent = replace(model, paired=model.early, late=model.early)
    np.testing.assert_allclose(consistent.probe(readings[0]), sessions[0])
    with pytest.raises(ValueError, match="Inconsistent"):
        replace(model, paired=-model.early, late=model.early).probe(readings[0])


def test_encoder_rejects_incomplete_or_invalid_native_data():
    x = eeg(6)
    for bad in (x[:-1], x * 1e6, x[:, :, :-1], x * 0, x * np.nan):
        with pytest.raises(ValueError):
            features(bad)


def test_every_probe_checks_all_vaults_even_after_rejection(monkeypatch):
    class Owner:
        def __init__(self, device):
            self.device = device
            self.restored = 0

        def restore(self):
            self.restored += 1
            return self

        def reopen(self):
            return self

    attempts = []

    def check(owner, device, sample):
        attempts.append((device, sample))
        # Include a false acceptance on B after A was rejected.
        return device == sample or sample == 1

    monkeypatch.setattr(muse, "recover_probe", check)
    gallery = {i: Owner(i) for i in [1, 2]}
    visits, passed = muse.verify(gallery, {4: {1: (None, 1), 2: (2, 2)}, 5: {2: (2, 2)}})
    assert visits["4"]["readings"]["B"]["other_verified"] == 1
    assert visits["4"]["readings"]["A"]["other_rejected_before_gate"] == 1
    assert visits["5"]["readings"]["A"]["other_attempts"] == 1
    assert len(attempts) == 10
    assert passed == {(4, 2), (5, 2)}
    assert all(row.restored == 1 for row in gallery.values())
