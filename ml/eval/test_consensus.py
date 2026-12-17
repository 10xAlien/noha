"""Paired comparison checks. No external recordings needed."""

import json
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import normalize

from ml.eval import consensus as study


def test_robust_center_and_degenerate_input():
    a, b = np.eye(2)
    np.testing.assert_allclose(study.median(np.stack([a, a, b])), a, atol=1e-6)
    np.testing.assert_allclose(study.median(np.stack([a, b])), normalize(a + b))
    with pytest.raises(ValueError):
        study.median(a[None])
    with pytest.raises(ValueError):
        study.median(np.stack([a, -a]))


def test_fixed_single_and_disjoint_blocks_without_retry():
    pair = np.random.default_rng(123).normal(scale=1e-5, size=(2, 4, 9600))
    model = Mock()
    model.embed.side_effect = np.eye(3)
    result = study.measure(model, pair)
    for actual, expected in zip(
        model.embed.call_args_list, np.split(pair, 3, axis=-1), strict=True
    ):
        np.testing.assert_array_equal(actual.args[0], expected)
    np.testing.assert_array_equal(result.single, np.eye(3)[0])
    np.testing.assert_allclose(result.consensus, normalize(np.ones(3)))
    # The first block fails. The next two can form a consensus only.
    model.embed.side_effect = np.eye(2)
    pair[0, :, :3200] = 0
    result = study.measure(model, pair)
    assert result.single is None
    np.testing.assert_allclose(result.consensus, normalize(np.ones(2)))
    # Two valid blocks but only nine clean epochs. Fail closed.
    pair[1, :, 3200:3840] = 0
    model.embed.side_effect = np.eye(2)
    assert study.measure(model, pair) == study.Reading(None, None)
    with pytest.raises(ValueError):
        study.measure(model, pair[..., :-1])


def test_calibration_has_no_test_or_genuine_comparisons(monkeypatch):
    enrollment = Mock(side_effect=lambda _, person: person)

    def capture(_, person, session, minute):
        assert person in range(33, 45) and session == 3 and minute in (1, 2)
        return study.Reading(person, person + 100)

    monkeypatch.setattr(study, "enrollment", enrollment)
    monkeypatch.setattr(study, "capture", capture)
    monkeypatch.setattr(study.drift, "mask", lambda owner, _: owner)

    def strength(owner, reading):
        assert owner in range(33, 45) and owner != reading % 100
        return reading / 100

    monkeypatch.setattr(study.drift, "_confidence", strength)
    cal = study.calibrate(Mock())
    assert [call.args[1] for call in enrollment.call_args_list] == list(range(33, 45))
    assert cal["single"]["comparisons"] == cal["consensus"]["comparisons"] == 1320
    assert cal["cutoff"] == cal["consensus"]["candidate"] > cal["single"]["candidate"]
    assert cal["single"]["accepted_at_common_cutoff"] == 0


def test_frozen_cutoff_and_separation(monkeypatch):
    model = Mock()
    capture = Mock(return_value=study.Reading(None, None))
    monkeypatch.setattr(study.joint, "train", lambda: model)
    monkeypatch.setattr(study, "capture", capture)
    monkeypatch.setattr(study, "calibrate", lambda _: pytest.fail("Unexpected recalibration"))

    def issue(encoder, cutoff):
        capture.assert_not_called()
        assert encoder is model and cutoff == 1.154985430450035
        return [[None] * 16], 16

    monkeypatch.setattr(study, "issue", issue)
    result = study.report()
    assert [c.args[1:] for c in capture.call_args_list] == [
        (s, 3, m) for m in range(1, 6) for s in range(45, 61)
    ]
    run = result["runs"][0]
    assert run["enrollment_unusable"] == 16
    assert run["single_failed_including_enrollment"] == 80
    assert run["consensus_failed_including_enrollment"] == 80


def test_both_arms_are_evaluated_and_unusable_readings_count(monkeypatch):
    gallery = [Mock(), None, Mock()]
    probes = {
        minute: [study.Reading(1, 0), study.Reading(None, 1), study.Reading(1, 1)]
        for minute in study.MINUTES
    }
    recover = Mock(side_effect=lambda cred, dev, v: bool(v))
    monkeypatch.setattr(study, "recover_probe", recover)
    result = study.verify(gallery, 1, probes)
    assert result["genuine"]["both"] == result["genuine"]["single_only"] == 5
    assert result["different"]["attempts"] == 20
    assert result["different"]["consensus_only_with_unusable_single"] == 10
    assert result["consensus_failed_including_enrollment"] == 10
    assert result["single_failed_including_enrollment"] == 5
    assert recover.call_count == 50
    for owner in (gallery[0], gallery[2]):
        owner.restore.assert_called_once()
        assert owner.restore.return_value.reopen.call_count == 5
    with pytest.raises(ValueError, match="Incomplete"):
        study.verify(gallery, 1, {1: probes[1]})


@pytest.mark.slow
def test_same_sealed_credential_signs_in_both_arms_after_restore(monkeypatch):
    rng = np.random.default_rng(875)
    unit = normalize(rng.normal(size=291))
    first, second, one, two = normalize(unit + rng.normal(scale=0.001, size=(4, 291)))
    monkeypatch.setattr(study, "HELD_OUT", range(45, 47))
    monkeypatch.setattr(study, "RUNS", 1)
    capture = Mock(side_effect=[study.Reading(None, v) for v in (first, second, None, None)])
    monkeypatch.setattr(study, "capture", capture)
    (gallery,), failed = study.issue(Mock(), study.FROZEN["cutoff"])
    assert [c.args[1:] for c in capture.call_args_list] == [
        (person, s, 1) for person in (45, 46) for s in (1, 2)
    ]
    result = study.verify(
        gallery,
        failed,
        {
            minute: [study.Reading(one, two), study.Reading(-one, -two)]
            for minute in study.MINUTES
        },
    )
    assert result["genuine"]["both"] == 5
    assert result["different"]["neither"] == 5


def test_aggregate_keeps_all_paired_comparisons():
    report = json.loads(study.OUTPUT.with_name("consensus.json").read_text())
    assert report["calibration"] == study.FROZEN
    assert len(report["runs"]) == 3
    for run in report["runs"]:
        n = run["enrolled"]
        assert n + run["enrollment_unusable"] + run["enrollment_gate_failures"] == 16
        for arm in ("single", "consensus"):
            assert (
                run[f"{arm}_failed_including_enrollment"] + run["genuine"][f"{arm}_verified"]
                == 80
            )
            assert run[f"{arm}_every_minute"] <= n
        assert set(run["by_minute"]) == set("12345")
        for kind, attempts in (("genuine", 5 * n), ("different", 5 * n * 15)):
            total = run[kind]
            assert total["attempts"] == attempts
            assert (
                sum(total[k] for k in ("both", "neither", "consensus_only", "single_only"))
                == attempts
            )
            for arm in ("single", "consensus"):
                assert total[f"{arm}_verified"] + total[f"{arm}_failed"] == attempts
                assert 0 <= total[f"{arm}_unusable"] <= total[f"{arm}_failed"]
            for key, value in total.items():
                assert sum(row[kind][key] for row in run["by_minute"].values()) == value
