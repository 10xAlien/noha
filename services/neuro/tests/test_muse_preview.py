"""The public preview and the sealed profile share the same clean enrollment slots."""

from contextlib import contextmanager
from datetime import datetime
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, call

import numpy as np
import pytest
from noha import muse_recordings as replay
from noha.recordings import RecordingsError


@pytest.fixture
def source(monkeypatch):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.delenv("NOHA_MUSE_V5", raising=False)
    monkeypatch.setenv("NOHA_MUSE_V4", "1")
    monkeypatch.setattr(replay, "_summaries", Mock(return_value=[]))
    return replay.MuseRecordings()


@pytest.fixture
def archive(monkeypatch):
    roster = tuple(
        tuple(
            SimpleNamespace(path=f"{i}/{day}", start=datetime(2024, 1, day))
            for day in range(1, 6)
        )
        for i in range(1, 13)
    )
    opens = Mock()
    reads = Mock()

    @contextmanager
    def verified():
        opens()
        yield object(), roster

    def split(_, path):
        reads(path)
        first, second = (np.ones((25, 4), dtype=bool) for _ in range(2))
        first[0, 1] = False
        x = np.full((25, 4, 1), float(path.split("/")[0]))
        return (x, first), (-x, second)

    # Preview imports _source directly, while heroic.days opens it through its own module.
    monkeypatch.setattr(replay, "_source", verified)
    monkeypatch.setattr(replay.heroic, "_source", verified)
    monkeypatch.setattr(replay, "_split", split)
    return opens, reads


def test_verified_preview_and_concurrent_preparation_share_one_ordered_fit(
    source, archive, monkeypatch
):
    opens, reads = archive
    ready, resume = Event(), Event()
    encoder = Mock()
    encoder.enroll.return_value = np.ones((2, 64))

    def fit(pairs):
        ready.set()
        assert resume.wait(5)
        return encoder

    calibration = Mock(side_effect=fit)
    monkeypatch.setattr(replay.muse_v4_2.OneDayMuse, "fit", calibration)
    monkeypatch.setattr(replay.Credential, "enroll", Mock(side_effect=AssertionError))
    source.preview_signal(7)
    quality = source.preview(7)
    assert (quality.first, quality.second, quality.total, quality.required) == (24, 25, 25, 24)
    assert quality.perChannel.AF7 == 25 and quality.perChannel.AF8 == 24
    source.prepare_calibration()
    try:
        assert ready.wait(5)
        assert source.preview(1).first == 24
    finally:
        resume.set()
    profile = source._selected(replay.muse_v4_2.CUTOFF)
    _, used = source._enrollment(7, profile)
    assert profile.model() is encoder
    assert opens.call_count == 2
    assert sorted(c.args[0] for c in reads.call_args_list) == sorted(
        f"{i}/2" for i in range(1, 13)
    )
    calibration.assert_called_once()
    pairs = calibration.call_args.args[0]
    assert [pair[0][0, 0, 0] for pair in pairs] == list(range(1, 13))
    assert all(not slot.flags.writeable for pair in pairs for slot in pair)
    assert encoder.enroll.call_args.args[0] is pairs[6]
    assert replay._summaries.call_args.args[0] is pairs[6][0]
    np.testing.assert_array_equal(used, np.concatenate(pairs[6]))


def test_adaptive_pair_replaces_both_counts_and_the_chart(source, archive, monkeypatch):
    from data import muse_single

    x = np.ones((24, 4, 1))
    ok = np.ones((24, 4), dtype=bool)
    short = ok.copy()
    short[0, 1] = False
    monkeypatch.setattr(replay, "_split", lambda *_: ((x, short), (x, ok)))
    rescanned = (np.full((25, 4, 1), 7.0), np.full((24, 4, 1), -7.0))
    read = Mock(return_value=rescanned)
    monkeypatch.setattr(muse_single, "read", read)
    source.preview_signal(3)
    quality = source.preview(3)
    assert (quality.first, quality.second, quality.total) == (25, 24, 25)
    assert set(quality.perChannel.model_dump().values()) == {24}
    assert source._selected(replay.muse_v4_2.CUTOFF).load(3, 2) is rescanned
    assert replay._summaries.call_args.args[0] is rescanned[0]
    read.assert_called_once()


def test_latest_public_pair_is_bounded_and_each_digest_is_signed_again(
    source, archive, monkeypatch
):
    source.preview_signal(2)
    load = Mock(side_effect=lambda *_: (np.ones((24, 4, 1)), -np.ones((24, 4, 1))))
    model = Mock()
    verify = Mock()
    monkeypatch.setattr(replay, "verify_signature", verify)
    monkeypatch.setattr(replay.muse_single, "load", load)
    monkeypatch.setattr(replay.muse_v4_2.OneDayMuse, "fit", Mock(return_value=model))
    credential = Mock()
    credential.day_profile.return_value.cutoff = replay.muse_v4_2.CUTOFF
    for digest, minute in enumerate((1, 2, 3, 1), 1):
        source.sign(credential, bytes(32), 2, minute, bytes([digest]) * 32)
    assert load.call_args_list == [call(2, 4), call(2, 5), call(2, 4)]
    assert model.probe.call_count == credential.sign.call_count == verify.call_count == 4
    assert [c.args[0][0, 0, 0] for c in model.probe.call_args_list] == [1, -1, 1, 1]
    assert [c.args[2][0] for c in credential.sign.call_args_list] == [1, 2, 3, 4]


def test_corrupt_local_archive_does_not_warm_the_preview(source, tmp_path, monkeypatch):
    monkeypatch.setattr(replay.heroic, "CACHE", tmp_path)
    (tmp_path / replay.heroic.FILENAME).write_bytes(b"bad")
    monkeypatch.setattr(replay.heroic, "SIZE", 3)
    for operation in (source.preview, source.preview_signal):
        with pytest.raises(RecordingsError, match="Check the HEROIC"):
            operation(1)
    assert not source._visits


@pytest.mark.parametrize(
    ("v4", "v5", "name"),
    [("0", "0", "v3.1"), ("1", "0", "v4.2"), ("0", "1", "v5"), ("1", "1", "v5")],
)
def test_opt_in_only_sets_the_profile_for_new_enrollments(monkeypatch, v4, v5, name):
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.setenv("NOHA_MUSE_V4", v4)
    monkeypatch.setenv("NOHA_MUSE_V5", v5)
    adapter = replay.MuseRecordings()
    assert adapter.profile_name(None, bytes(32)) == name
    sealed = Mock()
    for cutoff, expected in ((replay.muse_v4_2.CUTOFF, "v4.2"), (replay.muse_v5.CUTOFF, "v5")):
        sealed.day_profile.return_value = replay.DayProfile(cutoff)
        assert adapter.profile_name(sealed, bytes(32)) == expected
    monkeypatch.setenv("NOHA_MUSE_V5", "yes")
    with pytest.raises(ValueError, match="NOHA_MUSE_V5"):
        replay.MuseRecordings()


def test_v5_preview_enrollment_and_return_share_one_fit(source, archive, monkeypatch):
    opens, reads = archive
    monkeypatch.setenv("NOHA_MUSE_V5", "1")
    adapter = replay.MuseRecordings()
    model = Mock()
    fit = Mock(return_value=model)
    issue = Mock()
    load = Mock(return_value=(np.ones((24, 4, 1)), -np.ones((24, 4, 1))))
    monkeypatch.setattr(replay.muse_v5.OneDayMuse, "fit", fit)
    monkeypatch.setattr(replay.muse_v4_2.OneDayMuse, "fit", Mock(side_effect=AssertionError))
    monkeypatch.setattr(replay.muse_single, "load", load)
    monkeypatch.setattr(replay.Credential, "enroll", issue)
    monkeypatch.setattr(replay, "verify_signature", Mock())

    adapter.preview_signal(3)
    assert adapter.preview(3).required == replay.muse_v5.MIN_CLEAN
    adapter.prepare_calibration()
    device = bytes(32)
    credential = adapter.enroll(3, device)
    sealed = issue.call_args.kwargs["profile"]
    assert sealed.cutoff == replay.muse_v5.CUTOFF
    credential.day_profile.return_value = sealed
    adapter.sign(credential, device, 3, 1, bytes(32))
    model.probe.assert_called_once()
    model.spatial.probe.assert_not_called()

    older = Mock()
    older.day_profile.return_value = replay.DayProfile(replay.muse_v4_2.CUTOFF)
    adapter.sign(older, device, 3, 2, bytes([1]) * 32)
    model.spatial.probe.assert_called_once()
    model.probe.assert_called_once()
    fit.assert_called_once()
    assert model.enroll.call_args.args[0] is fit.call_args.args[0][2]
    assert opens.call_count == 2 and reads.call_count == 12
    load.assert_called_once_with(3, 4)


def test_v5_cannot_enable_testnet(monkeypatch):
    from noha.replay import create_app

    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    for flag in ("NOHA_MUSE", "NOHA_MUSE_V5", "NOHA_TESTNET"):
        monkeypatch.setenv(flag, "1")
    with pytest.raises(ValueError, match="local signatures only"):
        create_app()
