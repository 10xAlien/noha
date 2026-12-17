"""External aggregate files stay separate from experiments and from each other."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi import HTTPException
from noha.history import external_history

METRICS = Path(__file__).resolve().parents[3] / "ml/metrics"


def _reference(path: Path) -> dict[str, Any]:
    return json.loads((METRICS / path.name).read_bytes())


def _invalid(path: Path, *, adjusted: bool = True) -> None:
    with pytest.raises(HTTPException) as error:
        external_history(path, adjusted=adjusted)
    assert error.value.status_code == 503
    assert error.value.detail == "Invalid historical aggregate metrics."


def test_separate_external_counts() -> None:
    original = external_history(METRICS / "longterm.json", adjusted=False)
    reserved = external_history(METRICS / "holdout.json", adjusted=True)
    assert set(original).isdisjoint(reserved)
    assert original == {
        "external_longterm_four_joint_" + key: count
        for key, count in {
            "runs": 3,
            "readings": 2,
            "participants": 16,
            "enrolled": 16,
            "owners_all": 16,
            "same_attempts": 32,
            "same_verified": 32,
            "same_opportunities": 32,
            "other_attempts": 480,
            "other_verified_min": 64,
            "other_verified_max": 65,
            "visit3_same_attempts": 16,
            "visit3_same_verified": 16,
            "visit4_same_attempts": 16,
            "visit4_same_verified": 16,
            "visit3_other_attempts": 240,
            "visit3_other_verified": 32,
            "visit4_other_attempts": 240,
            "visit4_other_verified_min": 32,
            "visit4_other_verified_max": 33,
        }.items()
    }
    assert reserved == {
        "external_holdout_four_joint_" + key: count
        for key, count in {
            "runs": 3,
            "readings": 2,
            "participants": 13,
            "enrolled": 13,
            "owners_all": 6,
            "same_attempts": 26,
            "same_verified": 16,
            "same_opportunities": 26,
            "other_attempts": 312,
            "other_verified": 0,
            "visit3_same_attempts": 13,
            "visit3_same_verified": 7,
            "visit4_same_attempts": 13,
            "visit4_same_verified": 9,
            "visit3_other_attempts": 156,
            "visit3_other_verified": 0,
            "visit4_other_attempts": 156,
            "visit4_other_verified": 0,
        }.items()
    }


@pytest.mark.parametrize("adjusted", [False, True])
def test_only_named_history_files(tmp_path: Path, adjusted: bool) -> None:
    name = "holdout" if adjusted else "longterm"
    path = tmp_path / f"{name}.json"
    local = tmp_path / f"{name}.local.json"
    local.write_bytes((METRICS / path.name).read_bytes())
    assert external_history(path, adjusted=adjusted) == {}
    _invalid(local, adjusted=adjusted)
    _invalid(path, adjusted=not adjusted)
    path.symlink_to(local)
    _invalid(path, adjusted=adjusted)
    path.unlink()
    for bad in (b"{", b"[]", b"x" * 65537):
        path.write_bytes(bad)
        _invalid(path, adjusted=adjusted)
    path.write_bytes((METRICS / ("longterm.json" if adjusted else "holdout.json")).read_bytes())
    _invalid(path, adjusted=adjusted)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("mode", "live"),
        ("evaluation_subjects", 16),
        ("site_development_subjects", 13),
        ("model", "unknown"),
        ("external_dataset", "unknown"),
        ("conditions", ["eyes closed", "eyes open"]),
        ("reference", "unknown"),
        ("channels", ["AF3", "AF4", "TP8", "TP7"]),
        ("enrollment_visit_ordinals", [1, 3]),
        ("probe_visit_ordinals", [2, 4]),
        ("restore_before_visit_ordinal", 3),
        ("adjustment", "unknown"),
        ("runs", []),
    ],
)
def test_wrong_experiment(tmp_path: Path, key: str, value: object) -> None:
    path = tmp_path / "holdout.json"
    path.write_text(json.dumps(_reference(path) | {key: value}))
    _invalid(path)


def test_invalid_counts_and_intersections(tmp_path: Path) -> None:
    path = tmp_path / "holdout.json"
    for key, value in (
        ("enrollment_attempts", 12),
        ("enrollment_unusable", 1),
        ("enrolled", True),
        ("verified_both_returns", 2),  # At least 7 + 9 - 13 distinct owners overlap.
        ("verified_both_returns", 8),
        ("genuine_verified_including_failed_enrollments", 17),
        ("genuine_opportunities_including_failed_enrollments", 25),
        ("by_visit_ordinal", dict[str, object]()),
    ):
        data = _reference(path)
        data["runs"][1][key] = value
        path.write_text(json.dumps(data))
        _invalid(path)
    for key, value in (
        ("attempts", 155),
        ("attempts", "156"),
        ("verified", False),
        ("verified", -1),
        ("verified", 157),
        ("unusable", 1),  # A single lost probe affects all enrolled credentials.
    ):
        data = _reference(path)
        data["runs"][2]["by_visit_ordinal"]["4"]["different"][key] = value
        path.write_text(json.dumps(data))
        _invalid(path)


def test_denominators_with_failed_enrollment_and_private_fields(tmp_path: Path) -> None:
    path = tmp_path / "holdout.json"
    data = _reference(path)
    data["measurements"] = {"external_holdout_four_joint_owners_all": 900}
    data["fixed_helper_cutoff"] = 99
    run = data["runs"][0]
    run.update(enrolled=12, enrollment_gate_failures=1)
    for visit in run["by_visit_ordinal"].values():
        visit["genuine"].update(attempts=12, individual={"score": 0.85})
        visit["different"].update(attempts=144)
    path.write_text(json.dumps(data))
    values = external_history(path, adjusted=True)
    assert all("score" not in key and "cutoff" not in key for key in values)
    prefix = "external_holdout_four_joint_"
    assert values[prefix + "same_opportunities"] == 26
    assert values[prefix + "same_attempts_min"] == 24
    assert values[prefix + "same_attempts_max"] == 26
    assert values[prefix + "other_attempts_min"] == 288
    assert values[prefix + "other_attempts_max"] == 312
    assert values[prefix + "owners_all"] == 6
