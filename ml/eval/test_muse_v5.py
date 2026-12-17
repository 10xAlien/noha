"""Pinned local v5 cohort, supplemental evidence and recovery checks."""

from dataclasses import replace

import numpy as np
import pytest
from noha import muse_portable as pair
from noha.encoder import normalize
from noha.muse import features
from noha.muse_v5 import CUTOFF, MIN_CLEAN

from data import heroic
from ml.eval import muse_v5 as study
from ml.eval.muse_v4_stress import Counts
from ml.eval.recovery import recover_probe


def test_protocol_and_sealed_route(monkeypatch, tmp_path) -> None:
    # Only the parent protocol checks archive availability and participant ordinals.
    monkeypatch.setattr(heroic, "CACHE", tmp_path)
    (tmp_path / heroic.FILENAME).touch()
    monkeypatch.setattr(heroic, "participants", lambda: tuple(range(1, 13)))
    study.check()
    spec = study.protocol()
    assert spec["fit"] == [2] and spec["evaluate"] == [4, 5]
    assert spec["restore_before"] == 5 and spec["minimum_clean_epochs"] == 24
    assert spec["sealed_cutoff"] == CUTOFF == 1.96
    q = normalize(np.random.default_rng(5).normal(size=128))
    key = study.issue(np.stack([q, q]), CUTOFF)
    restored = key.restore()
    assert restored.commitment == key.commitment
    assert restored.reopen().day_profile(restored.device).cutoff == CUTOFF
    assert recover_probe(restored.reopen(), restored.device, q)
    assert not recover_probe(restored.reopen(), restored.device, -q)


@pytest.fixture(scope="module")
def cohort():
    rng = np.random.default_rng(17)
    raw = rng.normal(0, 10e-6, size=(3, 2, MIN_CLEAN, 4, 1024))
    return study.Gallery.fit({i: (a, b) for i, (a, b) in enumerate(raw)}), raw


def test_supplemental_evidence_needs_one_consistent_direction(cohort) -> None:
    gallery, raw = cohort
    model = gallery.model
    q = pair.transform(raw[0, 0])
    duplicated = replace(model, first=np.stack([q] * 3), second=np.stack([q] * 3))
    assert duplicated._evidence(q).all()
    with pytest.raises(ValueError, match="Outside Muse"):
        duplicated.combine(features(raw[0, 0]), MIN_CLEAN, q)
    with pytest.raises(ValueError, match="Insufficient"):
        model.probe(raw[0, 0, :-1])


def test_every_offset_and_short_reading(cohort) -> None:
    gallery, raw = cohort
    counts = Counts()
    study.scan(raw[1, 0, :-1], gallery, 1, counts)
    assert counts.short_slots == counts.slots == 1 and counts.windows == 0
    study.scan(np.concatenate((raw[1, 0], raw[1, 1, :2])), gallery, 1, counts)
    assert counts.windows == 6 and counts.other_pairs == 12
    assert counts.scored_pairs == counts.accepted_windows * 2
    assert not any(counts.other_signatures)
