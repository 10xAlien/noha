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


def test_guard_pins_and_rejection():
    from noha.muse_guard import GuardedMuse

    assert json.loads(muse.LOCK.with_name("muse-v2.json").read_text()) == muse.guard_protocol()
    guard = GuardedMuse.fit([(eeg(i), eeg(i + 4)) for i in range(4)])
    # The guard is upstream of the fixed projection and cannot override its refusals.
    readings = (eeg(1), eeg(2))
    np.testing.assert_allclose(guard.enroll(readings), guard.encoder.enroll(readings))
    empty = replace(guard.encoder, projection=np.zeros((WIDTH, WIDTH)))
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        replace(guard, encoder=empty).probe(readings[0])
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        guard.probe(eeg(999) * 1.5)


def test_recorded_controls_cover_the_full_population():
    from data import ahn
    from ml.eval import muse_controls

    def read(stem):
        return json.loads(muse.OUTPUT.with_name(stem + ".json").read_text())

    controls = read("muse-controls")
    assert controls["source_manifest_sha256"] == ahn.MANIFEST_SHA256
    assert controls["guard"] == muse.guard_protocol()
    groups = controls["sets"]
    eligible = set(range(1, 31)) - {5, 6, 7}
    assert len(muse_controls.split(eligible)) == groups["development"]["people"] == 9
    assert groups["confirmation"]["people"] == 18
    assert sum(group["recordings"] for group in groups.values()) == 102
    for group in groups.values():
        assert sum(group["early_rejections"].values()) == group["recordings"]
        assert group["reaching_helper_per_run"] == 0
        assert group["recoveries"] == [0] * 5
    earlier = read("muse-v1-controls")
    assert [sum(t.values()) for t in earlier["recoveries_by_run"]] == [31, 30, 30, 30, 32]
    unseen = read("muse-unseen")
    assert unseen["guard"] == muse.guard_protocol()
    assert unseen["folds"] == 12 and unseen["readings"] == 40
    assert unseen["reaching_gate_per_run"] == 33
    assert unseen["other_verified"] == [0] * 5


@pytest.mark.parametrize(
    ("study", "both", "passed"), [("muse", 8, (16, 17)), ("muse-paired", 9, (19,))]
)
def test_guarded_results(study, both, passed):
    result = json.loads(muse.OUTPUT.with_name(study + ".json").read_text())
    assert result["protocol"]["guard"] == muse.guard_protocol()
    assert result["enrolled"] == 12 and result["return_days"] == 20
    assert result["same_returns_every_run"]["both_on_return_days"] == both
    assert result["same_returns_every_run"]["people_at_least_once"] == 6
    assert len(result["runs"]) == 5
    for run in result["runs"]:
        slots = [slot for day in run["visits"].values() for slot in day["readings"].values()]
        assert sum(slot["owner_attempts"] for slot in slots) == 40
        assert sum(slot["owner_verified"] for slot in slots) in passed
        assert sum(slot["other_attempts"] for slot in slots) == 440
        assert sum(slot["other_rejected_before_gate"] for slot in slots) == 209
        assert sum(slot["other_verified"] for slot in slots) == 0
        assert sum(day["both"] for day in run["visits"].values()) == both
