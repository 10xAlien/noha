"""Keep short recovery comparisons matched across encoder and projection choices."""

import json
from unittest.mock import Mock

import numpy as np
import pytest
from noha.encoder import Encoder
from noha.vault.gate import Credential

from data import visits
from ml.eval import recovery, short_recovery, visit_recovery


def test_profile_is_explicit_and_legacy_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    sample = np.random.default_rng(7).normal(0, 1e-5, (4, 640))
    data = np.tile(sample, (2, 2, 1, 15))
    enroll = Mock(side_effect=ValueError("Insufficient reliable bits"))
    monkeypatch.setattr(Credential, "enroll", enroll)
    encoder = Encoder.load()
    recovery.evaluate(encoder, data)
    recovery.evaluate(encoder, data, profile="drift-v1")
    profiles = [call.kwargs["profile"] for call in enroll.call_args_list]
    assert profiles == ["legacy", "legacy", "drift-v1", "drift-v1"]


def test_frozen_inputs_are_shared_between_arms(monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(3)
    groups = []

    def cohort(subjects):
        groups.append(subjects)
        return rng.normal(0, 1e-5, (4, 2, 4, 9600))

    evaluate = Mock(return_value={})
    monkeypatch.setattr(visits, "cohort", cohort)
    monkeypatch.setattr(recovery, "evaluate", evaluate)
    short_recovery.report()
    assert groups == [range(1, 33), range(33, 45), range(45, 61)]
    a, b, c = evaluate.call_args_list
    assert a.args[0] is b.args[0] and a.args[0].mode == "open"
    assert isinstance(c.args[0], visit_recovery.VisitEncoder)
    assert a.args[1] is b.args[1] is c.args[1]
    assert a.kwargs["profile"] == "legacy"
    assert b.kwargs["profile"] == c.kwargs["profile"] == "drift-v1"


@pytest.mark.slow
def test_real_drift_signatures_on_synthetic_control() -> None:
    sample = np.random.default_rng(14).normal(0, 1e-5, (4, 320))
    data = np.tile(sample, (2, 2, 1, 30))
    data[1] = 0
    row = recovery.evaluate(Encoder.load(), data, profile="drift-v1")
    assert row["enrolled"] == row["enrollment_quality_failures"] == 1
    assert row["genuine_trials"] == row["genuine_combined"] == 3
    assert row["impostor_trials"] == 3
    assert row["impostor_sign_attempts"] == row["impostor_combined"] == 0


def test_published_short_attempt_counts() -> None:
    report = json.loads(short_recovery.OUTPUT.read_text())
    assert report["mode"] == "replay"
    assert report["enrollment_seconds"] == 60
    assert report["probe_seconds"] == 20
    rows = report["measurements"]
    assert set(rows) == {
        "longitudinal_legacy",
        "longitudinal_drift_v1",
        "visit_metric_drift_v1",
    }
    for row in rows.values():
        assert row["enrollment_attempts"] == row["enrolled"] + row["enrollment_failures"] == 16
        assert row["enrollment_failures"] == sum(
            row[f"enrollment_{reason}_failures"] for reason in ("quality", "embedding", "gate")
        )
        for kind, n in (("genuine", 1), ("impostor", 15)):
            attempts = row[f"{kind}_trials"]
            assert attempts == row["enrolled"] * recovery.BLOCKS * n
            assert row[f"{kind}_recovered"] <= row[f"{kind}_sign_attempts"] <= attempts
            for count, rate in (
                ("matched", "match"),
                ("recovered", "recovery"),
                ("combined", "combined"),
            ):
                hits = row[f"{kind}_{count}"]
                assert 0 <= row[f"{kind}_combined"] <= hits <= attempts
                if attempts:
                    assert row[f"{kind}_{rate}_rate"] == round(hits / attempts, 6)
