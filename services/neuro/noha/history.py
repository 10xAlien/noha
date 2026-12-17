"""Validate and aggregate the public reference reports for local replay."""

from pathlib import Path
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .weighted import CUTOFF as WEIGHTED_CUTOFF

# Only these historical count fields can reach /metrics. Ignore calibration and metadata.
type Count = Annotated[int, Field(ge=0, le=1125)]
type Counts = dict[str, int]
_PEOPLE = 16


class _Aggregate(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", allow_inf_nan=False)


class _Attempts(_Aggregate):
    attempts: Count
    unusable: Count
    matched: Count
    verified: Count

    def check(self, expected: int) -> None:
        if (
            self.attempts != expected
            or not self.verified <= self.matched <= expected - self.unusable
        ):
            raise ValueError("Inconsistent verification totals")


class _MemoryRun(_Aggregate):
    enrolled: Count
    enrollment_unusable: Count
    enrollment_gate_failures: Count
    genuine: _Attempts
    different: _Attempts
    owners_by_verified_count_0_to_3: list[Count]

    def counts(self) -> Counts:
        owners = self.owners_by_verified_count_0_to_3
        if (
            self.enrolled + self.enrollment_unusable + self.enrollment_gate_failures != _PEOPLE
            or len(owners) != 4
            or sum(owners) != self.enrolled
            or sum(i * n for i, n in enumerate(owners)) != self.genuine.verified
        ):
            raise ValueError("Inconsistent enrollment or repeat counts")
        self.genuine.check(3 * self.enrolled)
        self.different.check(3 * self.enrolled * (_PEOPLE - 1))
        return {
            "enrolled": self.enrolled,
            "readings": 3,
            "same_attempts": self.genuine.attempts,
            "same_verified": self.genuine.verified,
            "other_attempts": self.different.attempts,
            "other_verified": self.different.verified,
            "owners_all": owners[3],
            "owners_at_least_two": owners[2] + owners[3],
        }


class _Minute(_Aggregate):
    genuine_attempts: Count
    genuine_verified: Count
    genuine_unusable: Count
    different_attempts: Count
    different_verified: Count
    different_unusable: Count

    def check(self, enrolled: int) -> None:
        if (
            self.genuine_attempts != enrolled
            or self.different_attempts != enrolled * (_PEOPLE - 1)
            or self.genuine_verified + self.genuine_unusable > self.genuine_attempts
            or self.different_verified + self.different_unusable > self.different_attempts
        ):
            raise ValueError("Inconsistent sealed attempts")


class _SealedRun(_Aggregate):
    enrolled: Count
    enrollment_failures: Count
    by_minute: dict[str, _Minute]
    verified_both_final_readings: Count
    verified_every_reading: Count

    def counts(self) -> Counts:
        if self.enrolled + self.enrollment_failures != _PEOPLE or set(self.by_minute) != set(
            "12345"
        ):
            raise ValueError("Incomplete sealed run")
        rows = [self.by_minute[k] for k in "12345"]
        for row in rows:
            row.check(self.enrolled)
        # The intersection cannot exceed either group or fall below their forced overlap.
        hits = [row.genuine_verified for row in rows]
        both = self.verified_both_final_readings
        every = self.verified_every_reading
        if not (
            sum(hits[3:]) - self.enrolled <= both <= min(hits[3:])
            and sum(hits[:3]) + both - 3 * self.enrolled <= every <= min(*hits[:3], both)
        ):
            raise ValueError("Inconsistent repeat counts")
        totals = {
            "enrolled": self.enrolled,
            "readings": 5,
            "same_unusable": sum(x.genuine_unusable for x in rows),
            "other_unusable": sum(x.different_unusable for x in rows),
            "owners_all": every,
            "owners_both_final": both,
        }
        for prefix, group in (("", rows), ("final_", rows[3:])):
            totals[prefix + "same_attempts"] = sum(x.genuine_attempts for x in group)
            totals[prefix + "same_verified"] = sum(x.genuine_verified for x in group)
            totals[prefix + "other_attempts"] = sum(x.different_attempts for x in group)
            totals[prefix + "other_verified"] = sum(x.different_verified for x in group)
        return totals


class _History(_Aggregate):
    mode: Literal["replay"]
    dataset: Literal["OpenNeuro ds004148"]
    evaluation_subjects: Literal[16]
    seconds_per_condition: Literal[60]
    conditions: list[str]
    enrollment_sessions: list[int]


class _MemoryProfile(_Aggregate):
    runs: list[_MemoryRun] = Field(min_length=3, max_length=3)


class _MemoryHistory(_History):
    profile: Literal["drift-v1"]
    probe_session: Literal[3]
    probe_minutes: list[int]
    four_positions: _MemoryProfile
    lab_cap_61: _MemoryProfile


class _SealedProfile(_Aggregate):
    runs: list[_SealedRun] = Field(min_length=3, max_length=3)


class _Study(_History, _SealedProfile):
    model: Literal[
        "MixedEncoder", "PhaseEncoder", "MarginEncoder", "ExtendedEncoder", "WeightedEncoder"
    ]
    enrollment_seconds_per_condition_per_session: Literal[60, 120] = 60
    return_session: Literal[3]
    restore_before_minute: Literal[5]


class _WeightedStudy(_Study):
    training_subjects: Literal[32]
    calibration_subjects: Literal[12]
    cutoff: float


def study(path: Path) -> dict[str, float]:
    """Serve only the sealed results of the named public studies."""
    try:
        if path.is_symlink() or path.name not in (
            "mixed.json",
            "phase.json",
            "margin.json",
            "extended.json",
            "weighted.json",
        ):
            raise ValueError("Unexpected study")
        schema = _WeightedStudy if path.stem == "weighted" else _Study
        report = schema.model_validate_json(path.read_bytes())
        if isinstance(report, _WeightedStudy) and report.cutoff != WEIGHTED_CUTOFF:
            raise ValueError("Unexpected weighted cutoff")
        if (
            report.enrollment_sessions != [1, 2]
            or report.conditions != ["open", "closed"]
            or report.enrollment_seconds_per_condition_per_session
            != (120 if path.stem in ("extended", "weighted") else 60)
            or path.stem.capitalize() + "Encoder" != report.model
        ):
            raise ValueError("Unexpected study configuration")
        return _range_counts("sealed_four_" + path.stem, report)
    except FileNotFoundError:
        return {}
    except (ValueError, OSError) as exc:
        raise HTTPException(503, "Invalid historical aggregate metrics.") from exc


class _SealedHistory(_History):
    return_session: Literal[3]
    restore_before_minute: Literal[5]
    final_minutes: list[int]
    joint: _SealedProfile
    paired: _SealedProfile


def _ranges(prefix: str, participants: int, rows: list[Counts]) -> dict[str, float]:
    """Each replicate reuses the same recordings. Preserve its denominator."""
    result: dict[str, float] = {
        prefix + "participants": participants,
        prefix + "runs": len(rows),
    }
    for field in rows[0]:
        values = [row[field] for row in rows]
        if min(values) == max(values):
            result[prefix + field] = values[0]
        else:
            result[prefix + field + "_min"] = min(values)
            result[prefix + field + "_max"] = max(values)
    return result


def _range_counts(name: str, profile: _MemoryProfile | _SealedProfile) -> dict[str, float]:
    return _ranges(f"crossday_{name}_", _PEOPLE, [run.counts() for run in profile.runs])


def historical(path: Path, *, sealed: bool) -> dict[str, float]:
    """Only accept the named reference files. Never follow a link to a local trial."""
    try:
        if path.name != ("sealed.json" if sealed else "crossday.json") or path.is_symlink():
            raise ValueError("Unexpected history path")
        raw = path.read_bytes()
        report = (_SealedHistory if sealed else _MemoryHistory).model_validate_json(raw)
        if report.enrollment_sessions != [1, 2] or report.conditions != ["open", "closed"]:
            raise ValueError("Unexpected recording configuration")
        if isinstance(report, _SealedHistory):
            if report.final_minutes != [4, 5]:
                raise ValueError("Unexpected final readings")
            return _range_counts("sealed_four_joint", report.joint) | _range_counts(
                "sealed_four_paired", report.paired
            )
        if report.probe_minutes != [1, 2, 3]:
            raise ValueError("Unexpected return readings")
        return _range_counts("memory_four_paired", report.four_positions) | _range_counts(
            "memory_cap61_paired", report.lab_cap_61
        )
    except FileNotFoundError:
        return {}
    except (ValueError, OSError) as exc:
        raise HTTPException(503, "Invalid historical aggregate metrics.") from exc


class _ExternalAttempts(_Aggregate):
    attempts: Count
    unusable: Count
    verified: Count

    def check(self, expected: int) -> None:
        if self.attempts != expected or self.unusable + self.verified > expected:
            raise ValueError("Inconsistent external attempts")


class _Return(_Aggregate):
    genuine: _ExternalAttempts
    different: _ExternalAttempts

    def check(self, enrolled: int, participants: int) -> None:
        self.genuine.check(enrolled)
        self.different.check(enrolled * (participants - 1))
        # Every probe is compared to each enrolled credential. A missing probe
        # contributes one unusable comparison per credential in the two pools.
        if enrolled:
            unusable, remainder = divmod(
                self.genuine.unusable + self.different.unusable, enrolled
            )
            if (
                remainder
                or not 0 <= unusable - self.genuine.unusable <= participants - enrolled
            ):
                raise ValueError("Inconsistent unusable probes")


class _ExternalRun(_Aggregate):
    enrollment_attempts: Count
    enrolled: Count
    enrollment_unusable: Count
    enrollment_gate_failures: Count
    by_visit_ordinal: dict[str, _Return]
    verified_both_returns: Count
    genuine_verified_including_failed_enrollments: Count
    genuine_opportunities_including_failed_enrollments: Count

    def counts(self, participants: int) -> Counts:
        if (
            self.enrollment_attempts != participants
            or self.enrolled + self.enrollment_unusable + self.enrollment_gate_failures
            != participants
            or set(self.by_visit_ordinal) != {"3", "4"}
            or self.genuine_opportunities_including_failed_enrollments != 2 * participants
        ):
            raise ValueError("Incomplete external run")
        visits = self.by_visit_ordinal
        for visit in visits.values():
            visit.check(self.enrolled, participants)
        hits = [visit.genuine.verified for visit in visits.values()]
        if sum(hits) != self.genuine_verified_including_failed_enrollments or not sum(
            hits
        ) - self.enrolled <= self.verified_both_returns <= min(hits):
            raise ValueError("Inconsistent external owner totals")
        totals = {
            "enrolled": self.enrolled,
            "readings": 2,
            "owners_all": self.verified_both_returns,
            "same_opportunities": self.genuine_opportunities_including_failed_enrollments,
        }
        for ordinal in ("3", "4"):
            visit = visits[ordinal]
            for label, group in (("same", visit.genuine), ("other", visit.different)):
                for suffix, count in (
                    ("attempts", group.attempts),
                    ("verified", group.verified),
                ):
                    key = f"{label}_{suffix}"
                    totals[f"visit{ordinal}_{key}"] = count
                    totals[key] = totals.get(key, 0) + count
        return totals


class _ExternalHistory(_Aggregate):
    mode: Literal["replay"]
    source_dataset: Literal["OpenNeuro ds004148"]
    external_dataset: Literal["OpenNeuro ds007176 v1.0.2"]
    training_subjects: Literal[32]
    model: Literal["JointEncoder"]
    channels: list[str]
    reference: Literal["FCz"]
    conditions: list[str]
    seconds_per_condition: Literal[60]
    enrollment_visit_ordinals: list[int]
    probe_visit_ordinals: list[int]
    restore_before_visit_ordinal: Literal[4]
    runs: list[_ExternalRun] = Field(min_length=3, max_length=3)

    def counts(self, cohort: str, participants: int) -> dict[str, float]:
        if (
            self.channels != ["AF3", "AF4", "TP7", "TP8"]
            or self.conditions != ["eyes open", "eyes closed"]
            or self.enrollment_visit_ordinals != [1, 2]
            or self.probe_visit_ordinals != [3, 4]
        ):
            raise ValueError("Unexpected external recording configuration")
        rows = [run.counts(participants) for run in self.runs]
        return _ranges(f"external_{cohort}_four_joint_", participants, rows)


class _LongtermHistory(_ExternalHistory):
    external_subjects: Literal[16]
    calibration_subjects: Literal[12]
    minimum_clean_four_second_windows: Literal[10]


class _HoldoutHistory(_ExternalHistory):
    evaluation_subjects: Literal[13]
    site_development_subjects: Literal[16]
    adjustment: Literal["Center, regularized symmetric whitening, unit normalization"]


def external_history(path: Path, *, adjusted: bool) -> dict[str, float]:
    """Keep the original external validation and site-adjusted holdout separate."""
    try:
        expected = "holdout.json" if adjusted else "longterm.json"
        if path.name != expected or path.is_symlink():
            raise ValueError("Unexpected external history path")
        if path.exists() and (not path.is_file() or path.stat().st_size > 65_536):
            raise ValueError("Unexpected external history file")
        raw = path.read_bytes()
        if adjusted:
            reserved = _HoldoutHistory.model_validate_json(raw)
            return reserved.counts("holdout", reserved.evaluation_subjects)
        original = _LongtermHistory.model_validate_json(raw)
        return original.counts("longterm", original.external_subjects)
    except FileNotFoundError:
        return {}
    except (ValueError, OSError) as exc:
        raise HTTPException(503, "Invalid historical aggregate metrics.") from exc
