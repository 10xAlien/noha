"""Exercise the exhaustive slice audit with local synthetic inputs only."""

from types import SimpleNamespace

import numpy as np
import pytest

from ml.eval import muse_v4_stress as stress


def test_every_contiguous_slice_of_at_least_minimum_width():
    n = stress.MIN_CLEAN + 5
    expected = {
        (start, stop) for start in range(n) for stop in range(start + stress.MIN_CLEAN, n + 1)
    }
    windows = list(stress.windows(n))
    assert windows[0] == slice(0, n)
    assert len(windows) == len(expected)
    assert {(w.start, w.stop) for w in windows} == expected
    assert not list(stress.windows(stress.MIN_CLEAN - 1))


def test_local_spectral_cache_matches_all_native_views_on_interior_windows():
    raw = np.random.default_rng(13).normal(0, 18e-6, size=(stress.MIN_CLEAN + 3, 4, 1024))
    cache = stress.epoch_features(raw)
    for window in stress.windows(len(raw)):
        actual = stress.summarize(cache[window])
        expected = stress.muse.features(raw[window])
        assert len(actual) == len(expected) == 7
        for x, y in zip(actual, expected, strict=True):
            np.testing.assert_allclose(x, y, rtol=1e-10, atol=1e-11)
    raw[-1, 0, :] = 0
    with pytest.raises(ValueError, match="clean"):
        stress.epoch_features(raw)


def test_challenge_only_other_people_above_screen(monkeypatch):
    sessions = {1: "owner", 2: "strict cutoff", 3: "positive"}
    scores = np.array([[1.0], [stress.SCREEN], [stress.SCREEN + 0.01]])
    gallery = stress.Gallery(None, sessions, scores)
    counts = stress.Counts()
    issued = []

    def issue(label):
        issued.append(label)
        return SimpleNamespace(reopen=lambda: label, device=b"local")

    monkeypatch.setattr(stress, "issue", issue)
    monkeypatch.setattr(stress, "recover_probe", lambda row, key, sample: row == "positive")
    sample = np.array([1.0])
    gallery.compare(sample, 1, counts, False)
    assert counts.flagged_pairs == 1 and counts.challenges == 0
    assert not issued
    gallery.compare(sample, 1, counts, True)
    assert counts.scored_pairs == 4 and counts.flagged_pairs == 2
    assert counts.challenges == 5 and issued == ["positive"] * 5
    assert counts.other_signatures == [1] * 5
    assert counts.maximum_other_cosine == pytest.approx(0.66)


def test_disagreement_between_cached_and_native_guard_is_fatal():
    raw = np.random.default_rng(78).normal(0, 18e-6, size=(stress.MIN_CLEAN, 4, 1024))

    def refuse(*_):
        raise ValueError("Outside Muse signal support")

    model = SimpleNamespace(probe=refuse, _encode_blocks=lambda *_: np.ones(2))
    gallery = stress.Gallery(model, {}, np.empty((0, 2)))
    with pytest.raises(RuntimeError, match="guards disagree"):
        stress.scan(raw, [(gallery, None, stress.Counts())], False)


@pytest.mark.parametrize(
    ("split", "windows", "external", "scored", "flagged"),
    [("development", 17841, 435, 59983, 0), ("confirmation", 15721, 931, 55374, 1)],
)
def test_archive_covers_both_galleries_and_each_flagged_pair(
    split, windows, external, scored, flagged
):
    import json
    from hashlib import sha256
    from pathlib import Path

    path = stress.MANIFEST.parents[1] / "metrics" / f"muse-v4.1-stress-{split}.json"
    result = json.loads(path.read_text())
    assert result["manifest_sha256"] == sha256(stress.MANIFEST.read_bytes()).hexdigest()
    assert result["evaluator_sha256"] == sha256(Path(stress.__file__).read_bytes()).hexdigest()
    assert result["verify_above_cosine"] == stress.SCREEN
    assert result["split"] == split
    rows = result["groups"]
    for name in ("enrolled", "omitted"):
        assert rows[name]["windows"] == windows
        assert rows[name]["other_pairs"] == windows * 11
    assert rows["external"]["windows"] == external
    assert rows["external"]["other_pairs"] == external * 12
    assert sum(row["scored_pairs"] for row in rows.values()) == scored
    assert sum(row["flagged_pairs"] for row in rows.values()) == flagged
    for row in rows.values():
        assert row["challenges"] == row["flagged_pairs"] * stress.RUNS
        assert row["other_signatures"] == [0] * stress.RUNS
