"""Synthetic inputs only. Keep the original UNIVERSE evaluation frozen."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pytest

from ml.eval import muse_quorum as q


def _capture(count, seed=0):
    return q.universe.Capture(
        datetime(2023, 1, 1) + timedelta(days=seed),
        np.random.default_rng(seed).normal(0, 10e-6, (4, count * q.muse.SAMPLES)),
        np.zeros(count, bool),
        np.zeros(count, bool),
        4 * count,
        0.01,
    )


def test_disjoint_slots_keep_every_clean_epoch_and_require_48_each():
    seen = set()
    capture = _capture(98)
    a, b = q._returns(capture, seen)
    assert len(seen) == 98
    clean = capture.volts.reshape(4, 98, -1).transpose(1, 0, 2)
    for slot, epochs in ((a, clean[:49]), (b, clean[49:])):
        assert slot.shape == (3, q.model.WIDTH)
        for descriptor, part in zip(slot, [epochs, epochs[:24], epochs[24:]], strict=True):
            np.testing.assert_allclose(descriptor, q.model.transform(part))
    with pytest.raises(ValueError, match="Repeated"):
        q._returns(capture, seen)
    first, second = q._returns(_capture(95), set())
    assert first is None and second is not None


@pytest.mark.parametrize("veto", [0, 1, 2, None])
def test_each_vote_can_veto_and_only_the_whole_reaches_recovery(monkeypatch, veto):
    a, b = np.eye(q.model.WIDTH)[:2]
    x = np.eye(q.model.WIDTH)[:3]
    row = SimpleNamespace(reopen=lambda: "owner", device=b"test")
    seen = []

    def matches(first, second, probes):
        assert first is a and second is b
        return np.argmax(probes, axis=-1) != veto if veto is not None else np.any(probes, -1)

    def recover(owner, device, sample):
        assert owner == "owner" and device == b"test"
        seen.append(sample)
        return True

    monkeypatch.setattr(q.model, "matches", matches)
    monkeypatch.setattr(q.model, "embedding", lambda descriptor: descriptor)
    monkeypatch.setattr(q.base, "recover_probe", recover)
    value = q._challenge(row, a, b, x)
    if veto is not None:
        assert value == q.base.Result.NO_MATCH and not seen
    else:
        assert value == q.base.Result.VERIFIED and len(seen) == 1
        np.testing.assert_array_equal(seen[0], x[0])


def test_missing_slots_remain_and_wrong_b_is_counted_after_restore(monkeypatch):
    issued = []
    checks = []

    def issue(samples, cutoff):
        assert samples.shape == (2, q.model.WIDTH) and cutoff == 1.95
        issued.append(samples)
        rebound = SimpleNamespace(reopen=lambda: "B", device=b"test")
        return SimpleNamespace(reopen=lambda: "A", device=b"test", restore=lambda: rebound)

    def recover(slot, device, sample):
        checks.append(slot)
        return True

    monkeypatch.setattr(q.base, "issue", issue)
    monkeypatch.setattr(q.base, "recover_probe", recover)
    monkeypatch.setattr(q.model, "embedding", lambda x: x)
    monkeypatch.setattr(q.model, "matches", lambda a, b, x: np.ones(x.shape[:-1], dtype=bool))
    pairs = [(1, 1, _capture(48), _capture(96, 1)), (2, 1, _capture(47, 2), _capture(95, 3))]
    report = q.evaluate(iter(pairs), (1, 2))
    assert "held_out" not in report
    assert report["people"] == 2 and report["enrolled"] == report["eligible_return_days"] == 1
    assert len(issued) == 5 and checks == ["A", "B", "B"] * 5
    for run in report["runs"]:
        assert run["owner_pairs_rejected"] == 1
        assert run["other"]["cohort_readings"] == 4
        assert run["other"]["short_probes"] == run["other"]["verified"] == 1
    assert q.base.wrong_match({"sites": {"synthetic": report}})


def test_follow_up_protocol_preserves_original_pins():
    spec = q.protocol()
    assert spec["runs"] == 5 and "Development" in spec["split"]
    assert (
        spec["minimum_clean_epochs"] == 24 and spec["minimum_return_epochs_per_reading"] == 48
    )
    assert spec["sha256"].items() >= q.base.protocol(False)["sha256"].items()
