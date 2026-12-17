"""One-date calibration, signal acceptance and signed-profile invariants."""

from unittest.mock import Mock, call

import numpy as np
import pytest
from noha import muse, muse_v4, muse_v4_1, muse_v4_2


def signal(seed: int):
    rng = np.random.default_rng(seed)
    noise = rng.normal(size=(muse_v4.MIN_CLEAN, 4, 1024))
    return (rng.normal(size=(4, 4)) @ noise + noise) * 5e-6


@pytest.fixture(scope="module")
def pairs():
    return [(signal(i), signal(i) + 0.05 * signal(i + 8)) for i in range(4)]


@pytest.mark.parametrize("profile", [muse_v4, muse_v4_1, muse_v4_2])
def test_public_fit_never_reads_the_second_calibration_date(monkeypatch, profile):
    load = Mock(side_effect=lambda person, day: (person, day))
    fit = Mock(return_value=object())
    monkeypatch.setattr(
        muse_v4.muse_capture if profile is muse_v4 else muse_v4_1.muse_single, "load", load
    )
    monkeypatch.setattr(profile.OneDayMuse, "fit", fit)
    assert profile.public_model.__wrapped__() is fit.return_value
    expected = [(i, 2) for i in range(1, 13)]
    assert load.call_args_list == [call(*x) for x in expected]
    fit.assert_called_once_with(expected)


@pytest.mark.parametrize("profile", [muse_v4, muse_v4_1])
def test_one_day_response_is_order_independent(pairs, profile):
    model = profile.OneDayMuse.fit(pairs)
    reversed_model = profile.OneDayMuse.fit(pairs[::-1])
    a, b = pairs[0]
    sessions = model.enroll((a, b))
    assert sessions.shape == (2, muse.WIDTH)
    assert not np.allclose(*sessions)
    np.testing.assert_allclose(model.probe(a), sessions[0])
    np.testing.assert_allclose(reversed_model.probe(a), sessions[0], atol=1e-10)
    np.testing.assert_allclose(np.linalg.norm(sessions, axis=1), 1)


@pytest.mark.parametrize("profile", [muse_v4, muse_v4_1, muse_v4_2])
def test_short_invalid_and_unsupported_signals_fail_closed(pairs, profile):
    model = profile.OneDayMuse.fit(pairs)
    a, b = pairs[0]
    with pytest.raises(ValueError, match="Insufficient development readings"):
        profile.OneDayMuse.fit(pairs[:2])
    for bad in (a[:-1], a * 0, a * np.nan, a * 1e6):
        with pytest.raises(ValueError, match="Insufficient clean Muse EEG"):
            model.probe(bad)
        with pytest.raises(ValueError, match="Insufficient clean Muse EEG"):
            model.enroll((bad, b))
    with pytest.raises(ValueError, match="Insufficient clean Muse EEG"):
        profile.OneDayMuse.fit([(a, b[:-1]), *pairs[1:]])
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        model.probe(signal(50))


def test_opt_in_only_changes_new_enrollments(monkeypatch):
    from noha import muse_recordings as replay
    from noha.vault.gate import UnlockError

    x = np.random.default_rng(409).normal(size=64)
    model = Mock()
    model.enroll.return_value = np.stack([x, x])
    model.probe.return_value = x
    load = Mock(return_value=(np.array([1]), np.array([2])))
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.setenv("NOHA_MUSE_V4", "1")
    monkeypatch.setattr(replay, "_summaries", lambda _: [])
    monkeypatch.setattr(replay.heroic, "days", lambda person: tuple(range(5)))
    monkeypatch.setattr(replay.muse_single, "load", load)
    monkeypatch.setattr(replay, "guarded_model", Mock(side_effect=AssertionError))
    monkeypatch.setattr(replay, "public_model", Mock(side_effect=AssertionError))
    monkeypatch.setattr(muse_v4_2, "public_model", lambda: model)
    device = bytes(range(32))
    profile = replay.MuseRecordings()
    credential = profile.enroll(1, device)
    assert credential.day_profile(device).cutoff == muse_v4_2.CUTOFF
    load.assert_called_once_with(1, 2)
    monkeypatch.delenv("NOHA_MUSE_V4")
    resumed = replay.MuseRecordings()
    assert resumed.sign(credential, device, 1, 1, bytes(32)).commitment == credential.commitment
    rotated = device[::-1]
    rebound = resumed.reissue(credential, device, 1, 2, rotated)
    assert rebound.day_profile(rotated).cutoff == muse_v4_2.CUTOFF
    assert rebound.commitment == credential.commitment
    model.probe.side_effect = ValueError("Unsupported")
    with pytest.raises(UnlockError):
        resumed.sign(rebound, rotated, 1, 3, bytes(32))
    monkeypatch.setenv("NOHA_MUSE_V4", "yes")
    with pytest.raises(ValueError, match="NOHA_MUSE_V4"):
        replay.MuseRecordings()


def test_background_preparation_shares_one_fit_and_never_issues_a_key(monkeypatch):
    from functools import cache
    from threading import Event

    from noha import muse_recordings as replay

    started, release = Event(), Event()
    fit = Mock()

    @cache
    def prepare():
        started.set()
        assert release.wait(5)
        return fit()

    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.setattr(muse_v4_2, "public_model", prepare)
    monkeypatch.setattr(replay.Credential, "enroll", Mock(side_effect=AssertionError))
    monkeypatch.setenv("NOHA_MUSE_V4", "1")
    source = replay.MuseRecordings()
    source.prepare_calibration()
    assert started.wait(5)
    release.set()
    assert replay._profile(muse_v4_2.CUTOFF).model() is fit.return_value
    fit.assert_called_once_with()


def test_joint_profile_is_invariant_to_wearer_order_including_refusals(pairs):
    normal = muse_v4_2.OneDayMuse.fit(pairs)
    reversed_model = muse_v4_2.OneDayMuse.fit(pairs[::-1])
    accepted = 0
    for a, b in pairs:
        sessions = normal.enroll((a, b))
        assert sessions.shape == (2, muse.WIDTH)
        assert not np.allclose(*sessions)
        np.testing.assert_allclose(np.linalg.norm(sessions, axis=1), 1)
        np.testing.assert_allclose(reversed_model.enroll((a, b)), sessions, atol=1e-10)
        for sample, expected in zip((a, b), sessions, strict=True):
            try:
                result = normal.probe(sample)
            except ValueError as error:
                assert str(error) == "Outside Muse signal support"
                with pytest.raises(ValueError, match="Outside Muse signal support"):
                    reversed_model.probe(sample)
            else:
                accepted += 1
                np.testing.assert_allclose(result, expected)
                np.testing.assert_allclose(reversed_model.probe(sample), expected, atol=1e-10)
    assert 0 < accepted < 2 * len(pairs)
