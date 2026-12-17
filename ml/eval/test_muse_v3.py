"""Check the Muse consensus protocol without any recorded EEG or ledger access."""

import json
from unittest.mock import Mock, call, create_autospec

import numpy as np
import pytest
from noha import muse_consensus
from noha.muse_consensus import ConsensusMuse

from data import ahn, heroic, muse, muse_capture
from ml.eval import muse as study
from ml.eval import muse_controls, muse_unseen
from ml.eval.muse import PEOPLE, RUNS, Version


@pytest.mark.parametrize(
    ("args", "version", "paired", "filename"),
    [
        ([], Version.CONSENSUS, False, "muse-v3"),
        (["--paired"], Version.PREVIOUS, True, "muse-paired"),
        (["--previous"], Version.PREVIOUS, False, "muse"),
        (["--original"], Version.ORIGINAL, False, "muse-v1"),
        (["--original", "--paired"], Version.ORIGINAL, True, "muse-v1-paired"),
    ],
)
def test_study_selection(args: list[str], version: Version, paired: bool, filename: str):
    assert study.parse_study(None, allow_paired=True, argv=args) == (version, paired)
    assert version.output("-paired" if paired else "").name == f"{filename}.local.json"
    if not paired:
        assert study.parse_study(None, argv=args) == (version, False)


def test_conflicting_or_unavailable_studies_fail():
    with pytest.raises(SystemExit):
        study.parse_study(None, argv=["--original", "--previous"])
    with pytest.raises(SystemExit):
        study.parse_study(None, argv=["--paired"])


def test_consensus_lock_precedes_data_access(monkeypatch: pytest.MonkeyPatch):
    manifest = json.loads(study.LOCK.with_name("muse-v3.json").read_text())
    assert manifest == study.consensus_protocol()
    assert manifest["source_manifest_sha256"] == ahn.MANIFEST_SHA256
    assert manifest["fit"] == [2, 3] and manifest["enroll"] == 2
    assert manifest["evaluate"] == [4, 5]
    monkeypatch.setattr(heroic, "participants", Mock(side_effect=AssertionError))
    monkeypatch.setattr(muse_consensus, "CUTOFF", muse_consensus.CUTOFF - 0.01)
    with pytest.raises(ValueError, match="pinned Muse consensus"):
        Version.CONSENSUS.checked_model()


def test_single_visit_issuance_and_rebound_cutoff(monkeypatch: pytest.MonkeyPatch):
    owner = np.random.default_rng(6).normal(size=128)
    capture = Mock(return_value=(owner, owner))
    monkeypatch.setattr(muse_capture, "load", capture)
    monkeypatch.setattr(muse, "load", Mock(side_effect=AssertionError))
    monkeypatch.setattr(muse, "development", Mock(side_effect=AssertionError))
    model = create_autospec(ConsensusMuse, instance=True)
    model.enroll.side_effect = np.stack
    galleries = study.enroll(Version.CONSENSUS, model, (7,))
    capture.assert_called_once_with(7, 2)
    assert len({gallery[7].commitment for gallery in galleries}) == RUNS
    for row in (galleries[0][7], galleries[0][7].restore()):
        assert row.reopen().day_profile(row.device).cutoff == muse_consensus.CUTOFF
    with pytest.raises(ValueError, match="visit 2 only"):
        study.enroll(Version.CONSENSUS, model, (7,), paired=True)


def test_exclusion_folds_fit_and_issue_without_probe_wearer(monkeypatch: pytest.MonkeyPatch):
    def days(person: int) -> range:
        return range(5 if person <= 8 else 4)

    people = [np.array([p], dtype=float) for p in PEOPLE]
    pairs = [(x, x) for x in people]
    monkeypatch.setattr(heroic, "participants", Mock(return_value=PEOPLE))
    monkeypatch.setattr(heroic, "days", days)
    monkeypatch.setattr(muse, "development", Mock(return_value=pairs))
    monkeypatch.setattr(muse, "load", Mock(side_effect=AssertionError))
    capture = Mock(return_value=pairs[0])
    monkeypatch.setattr(muse_capture, "load", capture)
    fits = Mock(side_effect=[Mock() for _ in PEOPLE])
    monkeypatch.setattr(ConsensusMuse, "fit", fits)
    monkeypatch.setattr(study, "issue", Mock())
    checked = Mock(return_value=False)
    monkeypatch.setattr(muse_unseen, "recover_probe", checked)
    result = muse_unseen.report()
    assert result["folds"] == fits.call_count == len(PEOPLE)
    assert result["readings"] == result["usable"] == 40
    assert result["other_verified"] == [0] * RUNS
    assert result["reaching_gate_per_run"] * RUNS == checked.call_count == 440 * RUNS
    expected: list[object] = []
    for excluded, fit in zip(PEOPLE, fits.call_args_list, strict=True):
        enrolled = [p for p in PEOPLE if p != excluded]
        assert [int(a[0]) for a, _ in fit.args[0]] == enrolled
        expected.extend(call(excluded, day) for day in (4, 5) if day == 4 or excluded <= 8)
        expected.extend(call(person, 2) for person in enrolled)
    assert capture.call_args_list == expected


def test_only_signal_refusals_count_as_early_rejections():
    model = create_autospec(ConsensusMuse, instance=True)
    model.probe.side_effect = ValueError("Unexpected model failure")
    with pytest.raises(ValueError, match="Unexpected model failure"):
        study.probe(model, np.zeros(1))


def test_external_controls_catch_injected_matches_and_broken_signer(
    monkeypatch: pytest.MonkeyPatch,
):
    # A known match among the controls must reach real signature verification.
    vector = np.random.default_rng(7).normal(size=128)
    sessions = [np.stack([vector, vector])]
    hits = muse_controls.signatures(sessions, {"first": [-vector], "second": [vector]})
    assert hits == {"first": 0, "second": 1}
    monkeypatch.setattr(muse_controls, "recover_probe", Mock(return_value=False))
    with pytest.raises(RuntimeError, match="signature control failed"):
        muse_controls.signatures(sessions, {"first": [], "second": []})


def test_archived_consensus_signatures():
    result = json.loads(study.OUTPUT.with_name("muse-v3.json").read_text())
    assert result["protocol"] == study.consensus_protocol()
    assert result["enrolled"] == 12 and result["return_days"] == 20
    assert result["same_returns_every_run"] == {
        "both_on_return_days": 12,
        "people_at_least_once": 8,
        "people_every_available_day": 6,
        "people_both_days": 4,
    }
    assert len(result["runs"]) == RUNS
    for run in result["runs"]:
        assert [run["visits"][day]["both"] for day in ("4", "5")] == [7, 5]
        slots = [slot for day in run["visits"].values() for slot in day["readings"].values()]
        assert sum(slot["owner_attempts"] for slot in slots) == 40
        assert sum(slot["other_attempts"] for slot in slots) == 440
        assert sum(slot["other_rejected_before_gate"] for slot in slots) == 165
        assert all(slot["other_verified"] == 0 for slot in slots)


def test_archived_consensus_controls():
    unseen = json.loads(study.OUTPUT.with_name("muse-v3-unseen.json").read_text())
    external = json.loads(study.OUTPUT.with_name("muse-v3-controls.json").read_text())
    assert unseen["protocol"] == external["protocol"] == study.consensus_protocol()
    assert unseen["folds"] == 12 and unseen["readings"] == 40
    assert unseen["comparisons_per_run"] == 440
    assert unseen["reaching_gate_per_run"] == 11 * unseen["usable"] == 11
    assert unseen["other_verified"] == [0] * RUNS
    assert external["positive_signatures_per_run"] == 12
    assert external["source_manifest_sha256"] == ahn.MANIFEST_SHA256
    for name, people, count in (("development", 9, 36), ("confirmation", 18, 66)):
        group = external["sets"][name]
        assert group["people"] == people
        assert group["recordings"] == sum(group["early_rejections"].values()) == count
        assert group["comparisons_per_run"] == count * 12
        assert group["reaching_gate_per_run"] == 0
        assert group["other_verified"] == [0] * RUNS


def test_minimum_length_excerpts_and_recorded_counts():
    from ml.eval.muse_short import excerpts

    n = muse_capture.MIN_CLEAN
    data = np.arange((n + 1) * 4 * 1024, dtype=float).reshape(n + 1, 4, 1024)
    assert not list(excerpts(data[:n]))
    head, tail = excerpts(data)
    np.testing.assert_array_equal(head, data[:-1])
    np.testing.assert_array_equal(tail, data[1:])

    report = json.loads(study.OUTPUT.with_name("muse-v3-short.json").read_text())
    assert report["protocol"] == study.consensus_protocol()
    assert report["excerpts"] == {"later": 70, "external": 198}
    assert report["attempts_per_run"] == {"owner": 70, "other": 770, "external": 2376}
    assert report["reaching_gate"] == {"later": 24, "external": 3}
    assert report["verified"] == [{"owner": 19, "other": 0, "external": 0}] * RUNS
