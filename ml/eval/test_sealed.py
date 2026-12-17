"""The return path receives only encrypted helpers and new recordings."""

import json
from dataclasses import fields
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import normalize
from noha.vault.gate import UnlockError

from ml.eval import crossday, sealed


def test_only_day_one_and_sealed_material_survive(monkeypatch):
    rng = np.random.default_rng(8)
    unit = normalize(rng.normal(size=97))
    first, second, fresh = normalize(unit + rng.normal(scale=0.003, size=(3, 97)))
    capture = Mock(side_effect=[first, second, None, second])
    monkeypatch.setattr(crossday, "capture", capture)
    monkeypatch.setattr(sealed, "HELD_OUT", range(45, 47))
    (gallery,) = sealed.issue(Mock(), 1.2, 1)
    assert [args.args[1:] for args in capture.call_args_list] == [
        (45, 1, 1),
        (45, 2, 1),
        (46, 1, 1),
        (46, 2, 1),
    ]
    local, rejected = gallery
    assert rejected is None
    assert [field.name for field in fields(local)] == ["device", "commitment", "sealed"]
    assert len(local.device) == len(local.commitment) == 32
    assert all(isinstance(getattr(local, field.name), bytes) for field in fields(local))
    rebound = local.restore()
    assert rebound.device != local.device and rebound.sealed != local.sealed
    assert rebound.commitment == local.commitment
    with pytest.raises(UnlockError):
        rebound.reopen().sign(fresh, local.device, bytes(32))
    assert sealed.recover_probe(rebound.reopen(), rebound.device, fresh)
    assert not sealed.recover_probe(rebound.reopen(), rebound.device, -fresh)


def test_return_roles_and_denominators(monkeypatch):
    owners = [Mock(), Mock(), None]
    probes = {1: [None, None, None], 4: [1, 1, None], 5: [1, 0, 0]}
    check = Mock(side_effect=lambda cred, dev, x: bool(x))
    monkeypatch.setattr(sealed, "recover_probe", check)
    result = sealed.verify(owners, probes)
    assert result["enrolled"] == 2 and result["enrollment_failures"] == 1
    assert result["verified_both_final_readings"] == 1
    assert result["verified_every_reading"] == 0
    fourth = result["by_minute"]["4"]
    assert fourth["different_attempts"] == 4
    assert fourth["different_unusable"] == fourth["different_verified"] == 2
    assert result["by_minute"]["5"]["genuine_verified"] == 1
    for owner in owners[:2]:
        owner.restore.assert_called_once()
        assert owner.reopen.call_count == 2
        assert owner.restore.return_value.reopen.call_count == 3
    with pytest.raises(ValueError):
        sealed.verify(owners, {5: probes[5]})


def test_calibration_never_reads_test_or_owner_scores(monkeypatch):
    people = [crossday.Record(i, (i,)) for i in range(12)]
    collect = Mock(return_value=people)
    monkeypatch.setattr(crossday, "collect", collect)
    monkeypatch.setattr(sealed.drift, "mask", lambda sessions, word: sessions)

    def score(i, j):
        assert i != j
        return (i * 12 + j) / 100

    monkeypatch.setattr(sealed.drift, "_confidence", score)
    model = Mock()
    result = sealed.calibrate(model)
    collect.assert_called_once_with(model, range(33, 45))
    assert result["comparisons"] == 660
    assert result["accepted"] <= 6
    people.clear()
    with pytest.raises(ValueError):
        sealed.calibrate(model)


def test_published_aggregate_is_consistent():
    data = json.loads(sealed.OUTPUT.with_name("sealed.json").read_text())
    assert data["restore_before_minute"] == 5
    for arm in ("joint", "paired"):
        calibration = data[arm]["calibration"]
        assert calibration["accepted"] / calibration["comparisons"] <= 0.01
        assert len(data[arm]["runs"]) == 3
        for run in data[arm]["runs"]:
            count = run["enrolled"]
            assert run["enrollment_failures"] + count == 16
            rows = run["by_minute"]
            assert list(rows) == list("12345")
            for row in rows.values():
                for name, n in (("genuine", count), ("different", count * 15)):
                    assert row[name + "_attempts"] == n
                    assert row[name + "_verified"] + row[name + "_unusable"] <= n
            for key in ("4", "5"):
                assert (
                    run["verified_every_reading"]
                    <= run["verified_both_final_readings"]
                    <= rows[key]["genuine_verified"]
                )


def test_demo_freezes_original_calibration_without_reading_local_reports(monkeypatch):
    reference = json.loads(sealed.OUTPUT.with_name("sealed.json").read_text())
    assert sealed.DEMO_CUTOFF == reference["joint"]["calibration"]["cutoff"]
    calibrate = Mock(side_effect=AssertionError("unexpected recalibration"))
    issue = Mock(return_value=[[None] * 16])
    model = Mock()
    monkeypatch.setattr(sealed, "calibrate", calibrate)
    monkeypatch.setattr(sealed, "issue", issue)
    monkeypatch.setattr(sealed.joint, "train", lambda: model)
    monkeypatch.setattr(crossday, "capture", Mock(return_value=None))
    summary = sealed.report()
    issue.assert_called_once_with(model, sealed.DEMO_CUTOFF, 1)
    assert "Other participants unlocked" in sealed.display(summary)
    assert set(summary["joint"]["runs"][0]["by_minute"]) == {"4", "5"}
