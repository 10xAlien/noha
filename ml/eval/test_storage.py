"""Synthetic storage controls. No browser, Keychain, dataset downloads or live input."""

import json
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import Matrix
from noha.vault import store
from noha.vault.drift import DayProfile
from noha.vault.keystore import KeyStoreError, MemoryKeyStore
from noha.vault.store import LocalVault, Locked, VaultError

from data import holdout as data
from data import longterm, visits
from ml.eval import holdout, storage


@pytest.fixture(autouse=True)
def no_native_storage(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden() -> None:
        pytest.fail("Native device storage must never be selected")

    monkeypatch.setattr(store, "MacKeychain", forbidden)


def _readings() -> Matrix:
    rng = np.random.default_rng(347)
    return rng.normal(size=64) + rng.normal(scale=0.01, size=(4, 64))


def test_missing_cache_aborts_without_writing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    path = tmp_path / "aggregate.json"
    monkeypatch.setattr(storage, "OUTPUT", path)
    for source in (longterm, visits):
        monkeypatch.setattr(source, "fetch", lambda *_: pytest.fail("Network access"))
        monkeypatch.setattr(
            holdout.original, "train", lambda source=source: source.fetch("missing")
        )
        with pytest.raises(RuntimeError, match="offline"):
            storage.main()
        assert not path.exists()


def test_all_enrollments_precede_probes_and_fit_uses_only_development(monkeypatch):
    model, adjustment = Mock(), Mock()
    development, fit, capture = Mock(), Mock(return_value=adjustment), Mock(return_value=None)
    monkeypatch.setattr(holdout.original, "train", lambda: model)
    monkeypatch.setattr(holdout, "development", development)
    monkeypatch.setattr(holdout.Adjustment, "fit", fit)
    monkeypatch.setattr(holdout, "capture", capture)
    result = storage.report()
    development.assert_called_once_with(model)
    fit.assert_called_once_with(development.return_value)
    assert [call.args for call in capture.call_args_list] == [
        (model, adjustment, person, k) for person in data.PEOPLE for k in (1, 2)
    ] + [(model, adjustment, person, k) for k in (3, 4) for person in data.PEOPLE]
    assert result["enrollment_unusable"] == len(data.PEOPLE) == 13
    assert result["enrolled"] == 0
    for counts in result["by_visit_ordinal"].values():
        assert counts == {"verified": 0, "denied": 0, "unusable": 0, "not_enrolled": 13}


@pytest.mark.slow
def test_synthetic_reopens_fixed_signers_and_cleans_up(monkeypatch):
    people = ("synthetic-a", "synthetic-b", "synthetic-c")
    rows = _readings()
    devices = []
    directories = []
    calls = []

    class Tracked(LocalVault):
        def __init__(self, directory, keys):
            assert isinstance(keys, MemoryKeyStore)
            super().__init__(directory, keys)
            self.keys = keys

        def enroll(self, sessions, *, profile, max_failures):
            assert profile == DayProfile(1.2) and max_failures == 3
            assert self.keys not in devices
            devices.append(self.keys)
            directories.append(self._path)
            return super().enroll(sessions, profile=profile, max_failures=max_failures)

        def prove(self, probe, *, expected_commitment):
            calls.append((self, expected_commitment))
            return super().prove(probe, expected_commitment=expected_commitment)

    def capture(_model, _adjustment, person, k):
        if person == people[1]:
            if k == 3:
                return -rows[k - 1]
            if k == 4:
                return None
        if person == people[2] and k == 2:
            return -rows[0]  # No consistent enrollment directions.
        return rows[k - 1]

    monkeypatch.setattr(data, "manifest", Mock())
    monkeypatch.setattr(data, "PEOPLE", people)
    monkeypatch.setattr(holdout.original, "train", Mock())
    monkeypatch.setattr(holdout, "development", Mock())
    monkeypatch.setattr(holdout.Adjustment, "fit", Mock())
    monkeypatch.setattr(holdout, "capture", capture)
    monkeypatch.setattr(storage, "LocalVault", Tracked)
    result = storage.report()
    assert result["enrolled"] == 2
    assert result["enrollment_gate_failures"] == 1
    assert result["verified_both_returns"] == 1
    assert result["by_visit_ordinal"] == {
        "3": {"verified": 1, "denied": 1, "unusable": 0, "not_enrolled": 1},
        "4": {"verified": 1, "denied": 0, "unusable": 1, "not_enrolled": 1},
    }
    assert [vault.keys for vault, _ in calls] == [devices[0], devices[1], devices[0]]
    assert calls[0][0] is not calls[2][0]
    assert calls[0][1] == calls[2][1] != calls[1][1]
    assert not any(directory.exists() for directory in directories)
    assert not any(name in json.dumps(result) for name in people)


@pytest.mark.slow
def test_denials_consume_budget_then_lockout_and_deletion(tmp_path: Path):
    rows = _readings()
    directory = tmp_path.resolve() / "control"
    keys = MemoryKeyStore()
    pin = LocalVault(directory, keys).enroll(rows[:2], profile=DayProfile(holdout.CUTOFF))
    owner = storage.Enrollment(directory, keys, pin)
    seen: set[bytes] = set()
    assert storage._prove(owner, rows[2], seen)
    for _ in range(3):
        assert not storage._prove(owner, -rows[2], seen)
    with pytest.raises(Locked):
        storage._prove(owner, rows[3], seen)
    assert len(seen) == 1
    reopened = owner.reopen()
    reopened.delete()
    assert not list(directory.iterdir())
    with pytest.raises(KeyStoreError):
        keys.read(reopened._slot)
    with pytest.raises(VaultError):
        storage._prove(owner, rows[3], seen)


@pytest.mark.slow
def test_storage_failures_are_never_scored_as_genuine_denials(tmp_path: Path):
    rows = _readings()
    directory = tmp_path.resolve() / "control"
    keys = MemoryKeyStore()
    pin = LocalVault(directory, keys).enroll(rows[:2], profile=DayProfile(holdout.CUTOFF))
    owner = storage.Enrollment(directory, keys, pin)
    seen: set[bytes] = set()
    with pytest.raises(VaultError):
        storage._prove(storage.Enrollment(directory, MemoryKeyStore(), pin), rows[2], seen)
    with pytest.raises(VaultError):
        storage._prove(storage.Enrollment(directory, keys, bytes(32)), rows[2], seen)
    (directory / "proof.vault").chmod(0o640)
    with pytest.raises(VaultError):
        storage._prove(owner, rows[2], seen)
    assert not seen
    (directory / "proof.vault").chmod(0o600)
    owner.reopen().delete()


def test_recorded_storage_aggregates():
    assert storage.OUTPUT.name == "storage.local.json"
    result = json.loads(storage.OUTPUT.with_name("storage.json").read_text())
    assert result["fixed_helper_cutoff"] == holdout.CUTOFF == 1.2
    assert result["ridge_in_mean_eigenvalues"] == holdout.RIDGE == 3
    assert result["evaluation_subjects"] == result["enrolled"] == len(data.PEOPLE) == 13
    assert result["storage_failures"] == 0
    assert result["genuine_opportunities_including_failed_enrollments"] == 26
    assert result["enrollment_visit_ordinals"] == [1, 2]
    assert result["reopen_visit_ordinals"] == [3, 4]
    counts = result["by_visit_ordinal"]
    assert set(counts) == {"3", "4"}
    assert all(sum(row.values()) == 13 for row in counts.values())
    hits = [row["verified"] for row in counts.values()]
    assert sum(hits) == result["genuine_verified_including_failed_enrollments"]
    assert max(0, sum(hits) - 13) <= result["verified_both_returns"] <= min(hits)
    assert not any(name in json.dumps(result) for name in data.PEOPLE)
