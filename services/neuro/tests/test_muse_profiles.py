"""Dispatch synthetic readings through the sealed Muse profiles and local gate."""

import numpy as np
import pytest
from noha import muse_recordings as replay
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential, UnlockError

DEVICE = bytes(range(32))
ROTATED = DEVICE[::-1]
VECTOR = np.random.default_rng(403).normal(size=64)
SESSIONS = np.stack([VECTOR, VECTOR])


@pytest.fixture
def source(monkeypatch):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.setattr(replay.heroic, "days", lambda person: (0, 1, 2, 8, 9))
    monkeypatch.setattr(replay, "_summaries", lambda epochs: [])

    def unexpected(*args):
        pytest.fail("Unexpected archive or model access")

    monkeypatch.setattr(replay.muse, "load", unexpected)
    monkeypatch.setattr(replay.muse_capture, "load", unexpected)
    monkeypatch.setattr(replay.muse, "candidates", unexpected)
    monkeypatch.setattr(replay, "public_model", unexpected)
    monkeypatch.setattr(replay, "guarded_model", unexpected)
    return replay.MuseRecordings()


@pytest.mark.parametrize("legacy", [False, True])
def test_authenticated_profile_persists_through_reissue(monkeypatch, source, legacy):
    assert replay.CUTOFF != replay.V2_CUTOFF
    cutoff = replay.V2_CUTOFF if legacy else replay.CUTOFF
    calls = []

    def load(person, ordinal):
        assert person == 1
        calls.append(("load", ordinal))
        return np.array([ordinal * 10]), np.array([ordinal * 10 + 1])

    class Model:
        def enroll(self, reads):
            calls.append(("enroll", *(read.item() for read in reads)))
            return SESSIONS

        def probe(self, epochs):
            calls.append(("probe", epochs.item()))
            return VECTOR

    monkeypatch.setattr(replay.muse if legacy else replay.muse_capture, "load", load)
    monkeypatch.setattr(replay, "guarded_model" if legacy else "public_model", Model)
    if legacy:
        credential = Credential.enroll(SESSIONS, DEVICE, profile=DayProfile(cutoff))
    else:
        credential = source.enroll(1, DEVICE)
        assert calls == [("load", 2), ("enroll", 20, 21)]
        calls.clear()
    assert credential.day_profile(DEVICE).cutoff == cutoff

    signed = source.sign(credential, DEVICE, 1, 1, bytes(32))
    assert signed.commitment == credential.commitment
    fresh = source.reissue(credential, DEVICE, 1, 2, ROTATED)
    assert fresh.commitment == credential.commitment
    assert fresh.day_profile(ROTATED).cutoff == cutoff
    source.sign(fresh, ROTATED, 1, 4, bytes([1]) * 32)
    assert calls == [
        ("load", 4),
        ("probe", 40),
        ("load", 4),
        ("probe", 41),
        ("load", 2),
        ("enroll", 20, 21),
        ("load", 5),
        ("probe", 51),
    ]


def test_unknown_cutoff_or_wrong_key_rejected_before_reading(monkeypatch, source):
    monkeypatch.setattr(source, "available", lambda *_: pytest.fail("Unexpected visit lookup"))
    almost = float(np.nextafter(replay.CUTOFF, np.inf))
    for cutoff, key in [(almost, DEVICE), (replay.CUTOFF, ROTATED)]:
        credential = Credential.enroll(SESSIONS, DEVICE, profile=DayProfile(cutoff))
        with pytest.raises(UnlockError):
            source.sign(credential, key, 1, 1, bytes(32))
        with pytest.raises(UnlockError):
            source.reissue(credential, key, 1, 2, ROTATED)


def test_failed_consensus_probe_stops_before_reissue(monkeypatch, source):
    class Reject:
        def probe(self, epochs):
            raise ValueError("Rejected signal")

    def load(person, ordinal):
        assert ordinal == 4
        return VECTOR, VECTOR

    monkeypatch.setattr(replay.muse_capture, "load", load)
    monkeypatch.setattr(replay, "public_model", Reject)
    credential = Credential.enroll(SESSIONS, DEVICE, profile=DayProfile(replay.CUTOFF))
    with pytest.raises(UnlockError):
        source.reissue(credential, DEVICE, 1, 1, ROTATED)


def test_enrollment_preview_uses_original_candidates_without_a_model(monkeypatch, source):
    mask = np.ones((15, 4), dtype=bool)
    mask[0, 1] = False
    expected = (1, 2)

    def candidates(person, ordinal):
        assert (person, ordinal) == expected
        return (None, mask), (None, mask)

    def load(person, ordinal):
        assert (person, ordinal) == expected
        return VECTOR, VECTOR

    monkeypatch.setattr(replay.muse, "candidates", candidates)
    monkeypatch.setattr(replay.muse, "load", load)
    preview = source.preview(1)
    assert preview.required == replay.muse_capture.MIN_CLEAN
    assert (preview.first, preview.second, preview.total) == (14, 14, 15)
    assert source.preview_signal(1) == []
