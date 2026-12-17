"""Offline v6 routing on synthetic samples only. Never open a real recording or server."""

from datetime import datetime, timedelta
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, call

import numpy as np
import pytest
from fastapi import HTTPException
from noha import muse_field as field
from noha import muse_recordings as replay
from noha import protocol as p
from noha.recordings import RecordingsError
from noha.replay_vault import ReplayVault
from noha.vault.gate import UnlockError

from data import heroic, universe, universe_wild
from scripts import demo


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for name in (
        "NOHA_RECORDINGS",
        "NOHA_MUSE_V4",
        "NOHA_MUSE_V5",
        "NOHA_OFFLINE",
        "NOHA_VAULT_DIR",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("NOHA_MUSE", "1")
    monkeypatch.setenv("NOHA_MUSE_V6", "1")
    monkeypatch.setenv("NOHA_TESTNET", "0")
    blocked = Mock(side_effect=AssertionError("Unexpected real archive or download"))
    for module, key in (
        (heroic, "_download"),
        (heroic, "days"),
        (replay, "_source"),
        (field, "_local"),
        (universe, "urlopen"),
        (universe_wild, "urlopen"),
    ):
        monkeypatch.setattr(module, key, blocked)


def test_field_reads_only_local_pinned_chronological_clean_epochs(monkeypatch):
    t = datetime(2022, 1, 1, 12)
    empty = np.zeros(53, dtype=bool)
    raw = np.random.default_rng(51).normal(0, 12e-6, (4, len(empty) * 1024))
    capture = universe.Capture(
        t + timedelta(days=2), raw, np.arange(53) == 6, np.arange(53) == 20, 212, 0.01
    )
    read = Mock(side_effect=lambda pin: pin.file)
    decode = Mock(return_value=capture)
    monkeypatch.setattr(field, "_local", read)
    monkeypatch.setattr(field, "_capture", decode)
    monkeypatch.setattr(field, "_rows", lambda data: iter([(t, [])]))
    a, b = field.load(112, 1)
    decode.assert_called_once_with("UN_112_Lab1.bin", extended=True)
    assert read.call_count == 1
    assert (len(a), len(b)) == (25, 26)
    assert not a.flags.writeable and not b.flags.writeable
    expected = np.delete(raw.reshape(4, 53, -1).transpose(1, 0, 2), [6, 20], axis=0)
    np.testing.assert_array_equal(np.concatenate((a, b)), expected)
    field.load(112, 2)
    decode.assert_called_with("UN_112_Wild.bin", extended=True)
    monkeypatch.setattr(field, "_rows", lambda data: iter([(capture.start, [])]))
    with pytest.raises(ValueError, match="later date"):
        field.load(112, 2)
    for person, visit in ((103, 1), (120, 2), (1, 1), (101, 3), (101, True), (101.0, 1)):
        with pytest.raises(ValueError, match="Unknown"):
            field.load(person, visit)


@pytest.mark.parametrize(
    "name,value",
    [
        ("NOHA_MUSE", "0"),
        ("NOHA_TESTNET", "1"),
        ("NOHA_TESTNET", ""),
        ("NOHA_MUSE_V4", "1"),
        ("NOHA_MUSE_V5", "1"),
        ("NOHA_MUSE_V6", "true"),
        ("NOHA_OFFLINE", "0"),
        ("NOHA_RECORDINGS", "private"),
    ],
)
def test_ambiguous_sources_and_network_refused_before_loading(monkeypatch, name, value):
    from noha import replay as server

    monkeypatch.setenv(name, value)
    monkeypatch.setattr(server, "_summaries", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError):
        server.create_app()
    with pytest.raises(SystemExit):
        demo._prepare_source("replay")


def test_launcher_requires_every_prefix_locally(monkeypatch):
    # Track the launcher environment write even when the flag was originally absent.
    monkeypatch.setenv("NOHA_OFFLINE", "1")
    monkeypatch.delenv("NOHA_OFFLINE")
    from os import environ

    read = Mock(side_effect=ValueError("checksum"))
    monkeypatch.setattr(field, "_local", read)
    with pytest.raises(SystemExit, match="Lab1 and Wild"):
        demo._prepare_source("replay")
    with pytest.raises(SystemExit, match="replay launcher"):
        demo._prepare_source("headset")
    read = Mock()
    monkeypatch.setattr(field, "_local", read)
    demo._prepare_source("replay")
    assert read.call_count == 44 and environ["NOHA_OFFLINE"] == "1"


def test_encoder_profile_must_match_before_loading(monkeypatch, tmp_path):
    changed = tmp_path / "profile.json"
    changed.write_bytes(field.MANIFEST.read_bytes() + b" ")
    with monkeypatch.context() as context:
        context.setattr(field, "MANIFEST", changed)
        with pytest.raises(ValueError, match="pinned"):
            replay.MuseRecordings()
    monkeypatch.setattr(field.muse_v6, "CUTOFF", 1.96)
    with pytest.raises(ValueError, match="pinned"):
        replay.MuseRecordings()


@pytest.fixture
def adapter(monkeypatch):
    def read(person, visit):
        n = 22 if (person, visit) in {(104, 1), (111, 2)} else 24
        x = np.full((n, 4, 1), person * 10.0 + visit)
        x.setflags(write=False)
        y = -x
        y.setflags(write=False)
        return x, y

    load = Mock(side_effect=read)
    fit = Mock()
    monkeypatch.setattr(field.muse_v6.OneDayMuse, "fit", fit)
    monkeypatch.setattr(field, "verify_cache", Mock())
    monkeypatch.setattr(field, "load", load)
    monkeypatch.setattr(replay, "_summaries", Mock(return_value=[]))
    return replay.MuseRecordings(), fit, load


def test_background_preparation_leaves_preview_available_and_shares_fit(adapter):
    source, fit, load = adapter
    ready, proceed = Event(), Event()

    def prepare(pairs):
        ready.set()
        assert proceed.wait(5)
        return fit.return_value

    fit.side_effect = prepare
    source.preview_signal(field.DEFAULT)
    source.prepare_calibration()
    try:
        assert ready.wait(5)
        assert source.preview(101).first == 24
    finally:
        proceed.set()
    assert source._selected(1.97).model() is fit.return_value
    fit.assert_called_once()
    assert load.call_count == len(field.PEOPLE)
    assert all(c.args[1] == 1 for c in load.call_args_list)


def test_profile_isolated_fit_bounded_return_cache_and_independent_signals(
    adapter, monkeypatch
):
    source, fit, load = adapter
    issue = Mock()
    verify = Mock()
    monkeypatch.setattr(replay.Credential, "enroll", issue)
    monkeypatch.setattr(replay, "verify_signature", verify)
    assert source.profile_name(None, b"") == "v6"
    source.preview_signal(101)
    assert source.preview(101).first == 24
    assert source.preview(104).first == 22
    with pytest.raises(RecordingsError, match="24 clean"):
        source.enroll(104, bytes(32))
    fit.assert_not_called()
    credential = source.enroll(101, bytes(32))
    sealed = issue.call_args.kwargs["profile"]
    assert sealed.cutoff == 1.97
    credential.day_profile.return_value = sealed
    fit.assert_called_once()
    enrolled = fit.call_args.args[0]
    assert [a[0, 0, 0] for a, _ in enrolled] == [i * 10 + 1 for i in field.PEOPLE if i != 104]
    assert fit.return_value.enroll.call_args.args[0] is enrolled[0]
    assert len(load.mock_calls) == 22 and all(c.args[1] == 1 for c in load.mock_calls)
    source.sign(credential, bytes(32), 101, 1, bytes(32))
    source.sign(credential, bytes(32), 101, 2, bytes([1]) * 32)
    assert [c.args[0][0, 0, 0] for c in fit.return_value.probe.mock_calls] == [1012, -1012]
    with pytest.raises(UnlockError):
        source.sign(credential, bytes(32), 111, 1, bytes(32))
    with pytest.raises(RecordingsError):
        source.sign(credential, bytes(32), 101, 3, bytes(32))
    source.sign(credential, bytes(32), 101, 1, bytes(32))
    assert load.call_args_list[-3:] == [call(101, 2), call(111, 2), call(101, 2)]
    assert verify.call_count == credential.sign.call_count == 3
    assert fit.call_count == 1
    credential.day_profile.return_value = replay.DayProfile(1.96)
    with pytest.raises(UnlockError):
        source.profile_name(credential, bytes(32))
    monkeypatch.setenv("NOHA_MUSE_V6", "0")
    with pytest.raises(UnlockError):
        replay.MuseRecordings()._selected(1.97)


def test_vault_roster_and_roles_are_enforced_before_matching(adapter, tmp_path):
    source, fit, load = adapter
    vault = ReplayVault(source, tmp_path)
    state = vault.snapshot()
    assert state.people == [i for i in range(101, 125) if i not in (103, 120)]
    assert state.defaultPerson == 117 and state.minutes == [1, 2]
    assert state.museProfile == "v6" and not state.testnet
    args = {"person": 124, "revision": state.revision}
    first = p.ReturnReading(**args, minute=1)
    second = p.LocalTransfer(**args, minute=2, amount="1.00", recipient="Ada")
    vault._check_selection(first)
    vault._check_selection(second)
    for rejected in (
        first.model_copy(update={"minute": 2}),
        second.model_copy(update={"minute": 1}),
        first.model_copy(update={"person": 103}),
        second.model_copy(update={"person": 1}),
        p.ReadingMinute(revision=state.revision, minute=2),
    ):
        with pytest.raises(HTTPException) as exc:
            vault._check_selection(rejected)
        assert exc.value.status_code == 422
    vault.testnet = True
    with pytest.raises(HTTPException, match="offline"):
        vault.check_review(None)
    credential = Mock()
    credential.day_profile.return_value = replay.DayProfile(1.96)
    forged = SimpleNamespace(
        muse=True,
        owner=117,
        credential=credential,
        device=bytes(32),
        wallet=SimpleNamespace(rules=[]),
        receipts={},
    )
    with pytest.raises(ValueError, match="original Muse"):
        vault._check_source(forged)
    fit.assert_not_called()
    load.assert_not_called()
