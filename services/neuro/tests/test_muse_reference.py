"""The public reference cache is an optional, independently pinned optimization."""

import os
from hashlib import sha256
from unittest.mock import Mock

import numpy as np
import pytest
from noha import muse_personal, muse_reference

from ml.eval import muse_v7 as study


@pytest.fixture
def synthetic(tmp_path, monkeypatch):
    # Fully synthetic summaries in reverse visit order. The real digest is never
    # substituted in application code.
    rng = np.random.default_rng(50)
    visits = {
        (101 + i // 3, 1 + i % 3): tuple(rng.normal(size=(4, 18, 56)) for _ in range(2))
        for i in reversed(range(28))
    }
    visits[111, 3] = (None, None)
    data = muse_reference._encode(visits)
    assert len(data) == muse_reference._SIZE
    source = Mock(return_value=visits)
    monkeypatch.setattr(muse_reference, "_development", source)
    monkeypatch.setattr(study, "_development", source)
    monkeypatch.setattr(muse_reference, "_DIRECTORY", tmp_path / ".cache")
    monkeypatch.setattr(muse_reference, "_DIGEST", sha256(data).hexdigest())
    return source, data, muse_reference._DIRECTORY / muse_reference._FILE


def _compare(a, b):
    for pair1, pair2 in zip(a, b, strict=True):
        for x, y in zip(pair1, pair2, strict=True):
            assert y.dtype == np.float64
            assert np.array_equal(x, y)
            assert not y.flags.writeable


def test_verified_bytes_match_original_selector_for_every_owner(synthetic):
    source, data, path = synthetic
    field = muse_personal.PersonalField(Mock())
    assert len(field.references(117)) == 28
    source.assert_called_once_with()
    assert path.read_bytes() == data
    assert path.stat().st_mode & 0o077 == 0
    for owner in muse_reference.muse_field.PEOPLE:
        original = study.references(owner)
        source.reset_mock()
        _compare(original, field.references(owner))
        source.assert_not_called()


@pytest.mark.parametrize(
    "case", ["truncated", "beyond_limit", "tampered", "symlink", "directory"]
)
def test_damaged_cache_falls_back_without_overwrite(synthetic, case, tmp_path):
    source, data, path = synthetic
    path.parent.mkdir()
    if case == "directory":
        path.mkdir()
    elif case == "symlink":
        target = tmp_path / "unrelated"
        target.write_bytes(data)
        path.symlink_to(target)
    else:
        altered = {
            "truncated": data[:-1],
            "beyond_limit": data + b"extra",
            "tampered": b"\x00" + data[1:],
        }[case]
        path.write_bytes(altered)
    assert len(muse_reference.references(101)) == 25
    source.assert_called_once_with()
    if case == "symlink":
        assert path.is_symlink() and target.read_bytes() == data
    elif case == "directory":
        assert path.is_dir()
    else:
        assert path.read_bytes() == altered


def test_platform_specific_results_remain_in_memory(synthetic, monkeypatch):
    source, _, path = synthetic
    monkeypatch.setattr(muse_reference, "_DIGEST", "0" * 64)
    assert len(muse_reference.references(117)) == 28
    assert not path.exists()
    source.assert_called_once_with()


def test_directory_symlink_cannot_redirect_writes(synthetic, tmp_path):
    source, _, path = synthetic
    external = tmp_path / "outside"
    external.mkdir()
    path.parent.symlink_to(external, target_is_directory=True)
    assert len(muse_reference.references(117)) == 28
    assert not list(external.iterdir())
    source.assert_called_once_with()


def test_invalid_owner_does_not_touch_disk(synthetic):
    source, _, path = synthetic
    for value in [True, 101.0, 103, 120, "117", None]:
        with pytest.raises(ValueError, match="Unknown"):
            muse_reference.references(value)
    source.assert_not_called()
    assert not path.parent.exists()


def test_refuse_corrupt_cache_if_official_source_missing(synthetic):
    source, _, path = synthetic
    source.side_effect = ValueError("Missing pinned raw data")
    path.parent.mkdir()
    path.write_bytes(b"bad")
    with pytest.raises(ValueError, match="Missing pinned raw data"):
        muse_reference.references(117)


@pytest.mark.slow
@pytest.mark.skipif(
    os.getenv("NOHA_TEST_PERSONAL") != "1", reason="Needs pinned UNIVERSE recordings"
)
def test_real_offline_reference_equivalence(tmp_path, monkeypatch):
    muse_personal.verify_profile()
    monkeypatch.setattr(muse_reference, "_DIRECTORY", tmp_path / ".cache")
    for owner in muse_reference.muse_field.PEOPLE:
        _compare(study.references(owner), muse_reference.references(owner))
