"""Evaluate one-date Muse calibration using signed challenges and three window positions."""

import json
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from secrets import token_bytes
from typing import Any

from noha.encoder import Matrix
from noha.muse_v4 import CUTOFF, MIN_CLEAN, OneDayMuse
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import ahn, heroic, muse_capture
from ml.eval.muse import (
    LOCK,
    PEOPLE,
    RETURNS,
    ROOT,
    RUNS,
    Probes,
    Version,
    probe,
    totals,
    verify,
)
from ml.eval.muse_controls import split
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

MANIFEST = LOCK.with_name("muse-v4.json")
OUTPUT = ROOT / "ml" / "metrics" / "muse-v4.local.json"
type Windows = tuple[Matrix, Matrix]
type Captures = dict[tuple[int, int], Windows]


def protocol() -> dict[str, object]:
    return {
        "fit": [2],
        "enroll": 2,
        "evaluate": list(RETURNS),
        "restore_before": 5,
        "runs": RUNS,
        "sealed_cutoff": CUTOFF,
        "minimum_clean_epochs": MIN_CLEAN,
        "controls": ["full", "first_and_last", "center", "extended"],
        "dataset_sha256": heroic.SHA256,
        "source_manifest_sha256": ahn.MANIFEST_SHA256,
        "sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "ml/models/muse-v3.json",
                "services/neuro/noha/muse_v4.py",
                "ml/eval/muse_v4.py",
                "ml/eval/muse.py",
                "ml/eval/muse_controls.py",
            )
        },
    }


def windows(epochs: Matrix) -> Iterator[tuple[str, Matrix]]:
    """Do not count the same start twice. The three shorter windows can overlap."""
    yield "full", epochs
    for width in (MIN_CLEAN, MIN_CLEAN + 8):
        if len(epochs) <= width:
            continue
        name = "first_and_last" if width == MIN_CLEAN else "extended"
        yield name, epochs[:width]
        yield name, epochs[-width:]
        start = (len(epochs) - width) // 2
        if start > 0:
            yield "center" if width == MIN_CLEAN else name, epochs[start : start + width]


def issue(sessions: Matrix) -> Local:
    device = token_bytes(32)
    credential = Credential.enroll(sessions, device, profile=DayProfile(CUTOFF))
    result = Local(device, credential.commitment, credential.sealed)
    if not recover_probe(result.reopen(), result.device, sessions[0]):
        raise RuntimeError("Positive signature control failed")
    return result


@dataclass
class Comparisons:
    readings: int = 0
    owner_attempts: int = 0
    other_attempts: int = 0
    reached: int = 0
    owner_verified: list[int] = field(default_factory=lambda: [0] * RUNS)
    other_verified: list[int] = field(default_factory=lambda: [0] * RUNS)

    def add(
        self,
        owner: int | None,
        sample: Matrix | None,
        galleries: list[dict[int, Local]],
        size: int = len(PEOPLE),
    ) -> None:
        self.readings += 1
        self.owner_attempts += int(owner is not None)
        self.other_attempts += size - int(owner is not None)
        if sample is None:
            return
        self.reached += 1
        if len(galleries) != RUNS or any(len(group) != size for group in galleries):
            raise RuntimeError("Incomplete signature challenge set")
        for k, gallery in enumerate(galleries):
            for person, row in gallery.items():
                if recover_probe(row.reopen(), row.device, sample):
                    counts = self.owner_verified if person == owner else self.other_verified
                    counts[k] += 1


def check() -> None:
    if json.loads(MANIFEST.read_text()) != protocol():
        raise ValueError("Restore the pinned Muse v4 protocol")
    Version.CONSENSUS.check()


def report() -> dict[str, Any]:
    check()
    # All reference voltages and fitted quantities come from exactly one visit.
    enrollment = {i: muse_capture.load(i, 2) for i in PEOPLE}
    model = OneDayMuse.fit(list(enrollment.values()))
    sessions = {i: model.enroll(pair) for i, pair in enrollment.items()}
    galleries = [{i: issue(values) for i, values in sessions.items()} for _ in range(RUNS)]
    roster = {(day, i) for i in PEOPLE for day in RETURNS if len(heroic.days(i)) >= day}
    if [sum(d == day for d, _ in roster) for day in RETURNS] != [12, 8]:
        raise ValueError("Unexpected return roster")
    readings: Captures = {(day, i): muse_capture.load(i, day) for day, i in sorted(roster)}
    controls: dict[str, dict[str, Comparisons]] = {}

    def counter(group: str, window: str) -> Comparisons:
        return controls.setdefault(group, {}).setdefault(window, Comparisons())

    full: Probes = {day: {} for day in RETURNS}
    for (day, person), pair in readings.items():
        full[day][person] = []
        for epochs in pair:
            for label, part in windows(epochs):
                sample = probe(model, part)
                if label == "full":
                    full[day][person].append(sample)
                else:
                    counter("enrolled", label).add(person, sample, galleries)

    runs = []
    stable = roster.copy()
    for gallery in galleries:
        visits, passed = verify(gallery, full)
        runs.append({"visits": visits, **totals(passed, roster)})
        stable &= passed

    catalog = ahn.catalog()
    if len(catalog) != 102 or len({p for p, _ in catalog}) != 27:
        raise ValueError("Unexpected external control roster")
    dev = split({p for p, _ in catalog})
    for person, task in catalog:
        group = "external_development" if person in dev else "external_confirmation"
        for label, part in windows(ahn.load(person, task)):
            counter(group, label).add(None, probe(model, part), galleries)

    for excluded in PEOPLE:
        remaining = {i: x for i, x in enrollment.items() if i != excluded}
        refit = OneDayMuse.fit(list(remaining.values()))
        retained = []
        for (_, person), pair in readings.items():
            if excluded == person:
                for epochs in pair:
                    for label, part in windows(epochs):
                        retained.append((label, probe(refit, part)))
        # A refused signal makes no key-recovery calls and remains in the denominator.
        if any(sample is not None for _, sample in retained):
            other = {i: refit.enroll(x) for i, x in remaining.items()}
            omitted = [{i: issue(x) for i, x in other.items()} for _ in range(RUNS)]
        else:
            omitted = []
        for label, sample in retained:
            counter("omitted", label).add(None, sample, omitted, len(remaining))

    return {
        "dataset": "HEROIC Muse 2 + Ahn Muse 2 controls",
        "scope": "Offline signature challenges. Each short window is a separate challenge. No payments.",
        "protocol": protocol(),
        "enrolled": len(enrollment),
        "return_days": len(roster),
        "runs": runs,
        "same_returns_every_run": totals(stable, roster),
        "controls": {
            group: {name: asdict(counter) for name, counter in tests.items()}
            for group, tests in controls.items()
        },
    }


def wrong_person_signed(result: dict[str, Any]) -> bool:
    return any(
        reading["other_verified"]
        for run in result["runs"]
        for visit in run["visits"].values()
        for reading in visit["readings"].values()
    ) or any(
        any(test["other_verified"])
        for group in result["controls"].values()
        for test in group.values()
    )


if __name__ == "__main__":
    result = report()
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    print(OUTPUT, result["same_returns_every_run"])
    if wrong_person_signed(result):
        raise SystemExit("A wrong-person signature verified. Inspect the report.")
