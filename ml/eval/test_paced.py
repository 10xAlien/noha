"""Check short-window isolation and paired recovery without any new EEG data."""

import json
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import WINDOW, normalize
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential
from scipy.signal import resample_poly

from data import visits
from ml.eval import paced


def test_native_short_prefix_has_no_signal_leakage_and_checks_the_file(
    monkeypatch, tmp_path: Path
):
    stem = visits.stem(45, 3)
    columns = "name\ttype\tunits\tsampling_frequency\n" + "".join(
        f"{name}\tEEG\tuV\t500\n" for name in visits.CAP_CHANNELS
    )
    channel_name = stem + "channels.tsv"
    data_name = stem + "eeg.eeg.m5"
    path = tmp_path / Path(data_name).name
    table = tmp_path / "channels.sha256"
    minute = tmp_path / "minute.sha256"
    (tmp_path / Path(channel_name).name).write_text(columns)
    table.write_text(f"{sha256(columns.encode()).hexdigest()} {channel_name}\n")
    monkeypatch.setattr(visits, "MANIFEST", table)
    monkeypatch.setattr(visits, "RETURN", minute)
    monkeypatch.setattr(visits, "CACHE", tmp_path)
    rng = np.random.default_rng(6)
    source = rng.normal(scale=10, size=(30000, 61)).astype("<f4")
    selected = visits.positions(columns.encode())
    expected = resample_poly(source[:10000, selected].T.astype(float) * 1e-6, 8, 25, axis=1)
    for later in (0, 1e5):
        source[10000:] = later
        content = source.tobytes()
        minute.write_text(f"{sha256(content).hexdigest()} {data_name}\n")
        path.write_bytes(content)
        np.testing.assert_allclose(paced._prefix(45, 5, False), expected)
    path.write_bytes(b"bad checksum")
    with pytest.raises(ValueError, match="checksum"):
        paced.short_read(Mock(), 45, 5)
    path.unlink()
    with pytest.raises(FileNotFoundError):
        paced.short_read(Mock(), 45, 5)


def test_only_clean_aligned_epochs_and_no_retry(monkeypatch):
    data = np.random.default_rng(2).normal(scale=1e-5, size=(2, 4, 5 * WINDOW))
    data[0, 1, :WINDOW] = 0
    read = Mock(side_effect=lambda person, minute, closed: data[int(closed)])
    monkeypatch.setattr(paced, "_prefix", read)
    model = Mock()
    assert paced.short_read(model, 45, 5) is model.embed.return_value
    np.testing.assert_array_equal(model.embed.call_args.args[0], data[..., WINDOW:])
    assert [c.args for c in read.call_args_list] == [(45, 5, False), (45, 5, True)]
    data[1, 1, WINDOW : 2 * WINDOW] = 0
    assert paced.short_read(model, 45, 5) is None
    data[0] = data[1]
    assert paced.short_read(model, 45, 5) is None
    model.embed.assert_called_once()
    for person, minute in ((44, 5), (45, 6), (45, 0)):
        with pytest.raises(ValueError):
            paced.short_read(model, person, minute)


def test_unchanged_enrollment_and_disjoint_return_minutes(monkeypatch):
    model = Mock()
    issue = Mock(return_value=[[None] * 16])
    full = Mock(return_value=None)
    short = Mock(return_value=None)
    monkeypatch.setattr(paced.phase, "train", lambda: model)
    monkeypatch.setattr(paced.sealed, "issue", issue)
    monkeypatch.setattr(paced.crossday, "capture", full)
    monkeypatch.setattr(paced, "short_read", short)
    calls = Mock()
    calls.attach_mock(issue, "issue")
    calls.attach_mock(short, "short")
    calls.attach_mock(full, "full")
    result = paced.report()
    assert calls.mock_calls[0][0] == "issue"
    issue.assert_called_once_with(model, 0.8375191198884061, 1)
    assert [c.args for c in full.call_args_list] == [(model, s, 3, 4) for s in range(45, 61)]
    assert [c.args for c in short.call_args_list] == [
        (model, s, m) for m in range(1, 6) for s in range(45, 61)
    ]
    assert result["enrollment_failures"] == 16
    assert result["genuine_including_enrollment_failures"]["paired_failed"] == 16


def test_match_claimant_across_restore_and_do_not_retry_leg(monkeypatch):
    owner = Mock()
    restored = owner.restore.return_value
    proof = Mock(side_effect=lambda key, device, sample: bool(sample))
    monkeypatch.setattr(paced, "recover_probe", proof)
    # Each wrong claimant succeeds on just one leg. Neither qualifies for the pair.
    short = {m: [1, 0, 1] for m in range(1, 6)}
    result = paced.verify([owner, None, None], short, [1, 1, 0])
    pair = result["same_claimant_pair"]
    assert pair["genuine"]["both_verified"] == 1
    assert pair["different"]["both_verified"] == 0
    assert pair["different"]["heartbeat_only"] == pair["different"]["probe_only"] == 1
    assert result["restored_probe"] == result["short_by_minute"]["5"]
    assert owner.restore.call_count == restored.reopen.call_count == 3
    assert proof.call_count == 18
    for i, call in enumerate(proof.call_args_list):
        assert call.args[1] is (restored.device if i % 6 == 5 else owner.device)
    with pytest.raises(ValueError, match="Incomplete"):
        paced.verify([owner, None, None], short, [1, 1])


def test_unusable_arms_are_failures_but_never_suppress_the_other_leg(monkeypatch):
    monkeypatch.setattr(paced, "recover_probe", lambda *args: True)
    probes = {m: [1, None] for m in range(1, 6)}
    result = paced.verify([Mock(), None], probes, [None, 1])
    assert result["same_claimant_pair"]["genuine"]["probe_only"] == 1
    assert result["same_claimant_pair"]["different"]["heartbeat_only"] == 1
    assert result["short_total"]["different"]["unusable"] == 5
    assert result["genuine_including_enrollment_failures"]["paired_failed"] == 2


@pytest.mark.slow
def test_synthetic_verification_from_original_and_restored_credential():
    rng = np.random.default_rng(302)
    direction = normalize(rng.normal(size=1059))
    first, second, full, short = normalize(direction + rng.normal(scale=0.0005, size=(4, 1059)))
    device = rng.bytes(32)
    record = Credential.enroll(
        np.stack([first, second]), device, profile=DayProfile(paced.CUTOFF)
    )
    local = paced.sealed.Local(device, record.commitment, record.sealed)
    result = paced.verify(
        [local, None], {m: [short, -short] for m in range(1, 6)}, [full, -full]
    )
    assert result["same_claimant_pair"]["genuine"]["both_verified"] == 1
    assert result["same_claimant_pair"]["different"]["neither_verified"] == 1
    assert result["short_total"]["genuine"]["verified"] == 5


def test_frozen_snapshot_preserves_every_denominator():
    report = json.loads(paced.OUTPUT.with_name("paced.json").read_text())
    assert report["fixed_full_read_cutoff"] == paced.CUTOFF == 0.8375191198884061
    assert report["issuances_per_owner"] == 1
    assert report["restored_probe"] == report["short_by_minute"]["5"]
    assert report["heartbeat_minute"] == 4
    assert report["restored_probe_minute"] == 5
    assert report["evaluation_subjects"] == report["enrollment_attempts"] == 16
    enrolled = report["enrolled"]
    assert enrolled + report["enrollment_failures"] == 16
    for key, count in (("genuine", enrolled), ("different", 15 * enrolled)):
        rows = [row[key] for row in report["short_by_minute"].values()]
        assert len(rows) == 5
        totals = report["short_total"][key]
        for field, value in totals.items():
            assert value == sum(r[field] for r in rows)
        for arm in [*rows, report["heartbeat"][key], report["restored_probe"][key]]:
            assert arm["attempts"] == count == arm["verified"] + arm["failed"]
            assert 0 <= arm["unusable"] <= arm["failed"]
        flow = report["same_claimant_pair"][key]
        both = flow["both_verified"]
        assert flow["attempts"] == count == both + flow["failed"]
        assert flow["either_unusable"] <= flow["failed"]
        assert (
            flow["failed"]
            == flow["neither_verified"] + flow["heartbeat_only"] + flow["probe_only"]
        )
        assert report["heartbeat"][key]["verified"] == both + flow["heartbeat_only"]
        assert report["restored_probe"][key]["verified"] == both + flow["probe_only"]
    all_attempts = report["genuine_including_enrollment_failures"]
    assert all_attempts["short_opportunities"] == 80
    assert all_attempts["short_failed"] + report["short_total"]["genuine"]["verified"] == 80
    for arm in ("heartbeat", "restored_probe"):
        assert all_attempts[arm + "_opportunities"] == 16
        assert all_attempts[arm + "_failed"] + report[arm]["genuine"]["verified"] == 16
    assert (
        all_attempts["paired_failed"] + report["same_claimant_pair"]["genuine"]["both_verified"]
        == 16
    )
