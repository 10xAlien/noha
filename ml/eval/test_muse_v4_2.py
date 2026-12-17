"""Exercise v4.2 protocol, cached inference and offline challenges on synthetic data."""

import json
from hashlib import sha256

import numpy as np
import pytest
from noha.encoder import Matrix, normalize
from noha.muse_v4_2 import CUTOFF, MIN_CLEAN

from ml.eval import muse_v4_1
from ml.eval import muse_v4_2 as study
from ml.eval.muse_v4_stress import Counts
from ml.eval.recovery import recover_probe


def test_single_date_manifest_extends_the_pinned_v41_chain() -> None:
    spec = json.loads(study.MANIFEST.read_text())
    assert spec == study.protocol()
    assert spec["fit"] == [2] and spec["enroll"] == 2
    assert spec["evaluate"] == [4, 5] and spec["restore_before"] == 5
    assert spec["sealed_cutoff"] == CUTOFF == 1.95
    assert spec["minimum_clean_epochs"] == MIN_CLEAN == 24
    previous = sha256(muse_v4_1.MANIFEST.read_bytes()).hexdigest()
    assert spec["sha256"]["ml/models/muse-v4.1.json"] == previous


@pytest.fixture(scope="module")
def gallery() -> study.Gallery:
    rng = np.random.default_rng(42)

    def session() -> Matrix:
        return rng.normal(0, 11e-6, size=(MIN_CLEAN, 4, 1024))

    return study.Gallery.fit({i: (session(), session()) for i in (1, 2, 3)})


def test_v42_stress_includes_interior_offsets_and_keeps_short_slots(
    gallery: study.Gallery,
) -> None:
    known, external = Counts(), Counts()
    epochs = np.random.default_rng(47).normal(0, 9e-6, size=(MIN_CLEAN + 2, 4, 1024))
    for slot in (epochs[: MIN_CLEAN - 1], epochs):
        study.scan(slot, [(gallery, 2, known), (gallery, None, external)], False)
    for counts in (known, external):
        assert counts.slots == 2 and counts.short_slots == 1
        assert counts.windows == 6
        assert counts.challenges == 0
    assert known.other_pairs == 12 and external.other_pairs == 18
    assert known.scored_pairs == known.accepted_windows * 2
    assert external.scored_pairs == external.accepted_windows * 3


def test_flagged_pair_requires_fresh_v42_credentials(gallery: study.Gallery) -> None:
    # This artificial duplicate tests the audit's ability to catch a false signature.
    sample = normalize(np.random.default_rng(812).normal(size=64))
    pair = np.stack([sample, sample])
    duplicate = study.Gallery(gallery.model, {1: pair}, sample[None, :])
    counts = Counts()
    duplicate.compare(sample, 1, counts, True)
    assert counts.scored_pairs == counts.challenges == 0
    duplicate.compare(sample, None, counts, False)
    assert counts.flagged_pairs == 1 and counts.challenges == 0
    duplicate.compare(sample, None, counts, True)
    assert counts.flagged_pairs == 2 and counts.challenges == 5
    assert counts.other_signatures == [1] * 5


def test_restore_preserves_v42_cutoff_and_rejects_an_opposite_probe() -> None:
    sample = normalize(np.random.default_rng(987).normal(size=64))
    row = study.issue(np.stack([sample, sample]))
    restored = row.restore()
    assert restored.commitment == row.commitment
    assert restored.reopen().day_profile(restored.device).cutoff == CUTOFF
    assert recover_probe(restored.reopen(), restored.device, sample)
    assert not recover_probe(restored.reopen(), restored.device, -sample)
