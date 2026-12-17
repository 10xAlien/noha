"""Paired-date credential routing and independent temporal support."""

from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from noha import muse_recordings as replay
from noha import muse_v3_1 as quorum
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential, UnlockError


def test_positive_direction_and_per_axis_threshold():
    direction = np.array([1.0, 0, 0])
    assert quorum.supported(direction, direction)
    assert quorum.supported(direction, np.array([2.0, 1, 0]))
    assert not quorum.supported(direction, -direction)
    assert not quorum.supported(direction, np.zeros(3))
    assert not quorum.supported(direction, np.array([1.0, 1, 0]))


@pytest.mark.parametrize("length", [0, 12, 24, 32, 35])
def test_short_reading_cannot_enter_the_paired_model(length):
    paired = Mock()
    model = quorum.QuorumMuse(paired)
    with pytest.raises(ValueError, match="Insufficient clean Muse EEG"):
        model.probe(np.zeros((length, 4, 1024)))
    paired.probe.assert_not_called()


def test_three_disjoint_votes_keep_the_original_response(monkeypatch):
    direction = np.array([1.0, 0, 0])
    epochs = np.arange(38)
    model = quorum.QuorumMuse(
        SimpleNamespace(
            probe=Mock(return_value=direction),
            analysis=np.eye(3),
            center=(),
            scale=(),
            reliability=(),
        )
    )
    feature = Mock(side_effect=lambda block: block)
    monkeypatch.setattr(quorum, "features", feature)
    monkeypatch.setattr(quorum, "_filter", lambda data, *_: (None, data))
    monkeypatch.setattr(quorum, "_vector", Mock(side_effect=[direction, -direction, direction]))
    np.testing.assert_array_equal(model.probe(epochs), direction)
    blocks = [entry.args[0] for entry in feature.call_args_list]
    assert [len(block) for block in blocks] == [13, 13, 12]
    np.testing.assert_array_equal(np.concatenate(blocks), epochs)
    monkeypatch.setattr(
        quorum, "_vector", Mock(side_effect=[direction, -direction, -direction])
    )
    with pytest.raises(ValueError, match="Inconsistent"):
        model.probe(epochs)


def test_profile_name_comes_from_authenticated_helper(monkeypatch):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.delenv("NOHA_MUSE_V4", raising=False)
    source = replay.MuseRecordings()
    device = bytes(range(32))
    assert source.profile_name(None, device) == "v3.1"
    monkeypatch.setenv("NOHA_MUSE_V4", "1")
    assert replay.MuseRecordings().profile_name(None, device) == "v4.2"
    sample = np.random.default_rng(77).normal(size=64)
    for cutoff, name in (
        (1.55, "v2"),
        (1.70, "v3"),
        (1.80, "v3.1"),
        (1.85, "v4"),
        (1.90, "v4.1"),
        (1.95, "v4.2"),
    ):
        cred = Credential.enroll(np.stack([sample, sample]), device, profile=DayProfile(cutoff))
        assert source.profile_name(cred, device) == name
        with pytest.raises(UnlockError):
            source.profile_name(cred, device[::-1])
