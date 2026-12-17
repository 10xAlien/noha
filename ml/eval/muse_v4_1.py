"""Evaluate one-date Muse calibration using signed challenges and three window positions."""

import json
from dataclasses import asdict
from hashlib import sha256
from secrets import token_bytes
from typing import Any

from noha.encoder import Matrix
from noha.muse_v4_1 import CUTOFF, MIN_CLEAN, OneDayMuse
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import ahn, heroic, muse_single
from ml.eval import muse_v4
from ml.eval.muse import (
    LOCK,
    PEOPLE,
    RETURNS,
    ROOT,
    RUNS,
    Probes,
    probe,
    totals,
    verify,
)
from ml.eval.muse_controls import split
from ml.eval.muse_v4 import Comparisons, windows, wrong_person_signed
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

MANIFEST = LOCK.with_name("muse-v4.1.json")
OUTPUT = ROOT / "ml" / "metrics" / "muse-v4.1.local.json"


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
                "ml/models/muse-v4.json",
                "data/muse_single.py",
                "services/neuro/noha/muse_v4_1.py",
                "ml/eval/muse_v4_1.py",
                "ml/eval/recovery.py",
                "ml/eval/sealed.py",
                "services/neuro/noha/vault/gate.py",
            )
        },
    }


def issue(sessions: Matrix) -> Local:
    device = token_bytes(32)
    credential = Credential.enroll(sessions, device, profile=DayProfile(CUTOFF))
    result = Local(device, credential.commitment, credential.sealed)
    if not recover_probe(result.reopen(), result.device, sessions[0]):
        raise RuntimeError("Positive signature control failed")
    return result


def check() -> None:
    if json.loads(MANIFEST.read_text()) != protocol():
        raise ValueError("Restore the pinned Muse v4.1 protocol")
    if not (heroic.CACHE / heroic.FILENAME).is_file():
        raise FileNotFoundError("Install the local HEROIC archive first")
    muse_v4.check()


def report() -> dict[str, Any]:
    check()
    # All reference voltages and fitted quantities come from exactly one visit.
    enrollment = {i: muse_single.load(i, 2) for i in PEOPLE}
    model = OneDayMuse.fit(list(enrollment.values()))
    sessions = {i: model.enroll(pair) for i, pair in enrollment.items()}
    galleries = [{i: issue(values) for i, values in sessions.items()} for _ in range(RUNS)]
    roster = {(day, i) for i in PEOPLE for day in RETURNS if len(heroic.days(i)) >= day}
    if [sum(d == day for d, _ in roster) for day in RETURNS] != [12, 8]:
        raise ValueError("Unexpected return roster")
    readings = {(day, i): muse_single.load(i, day) for day, i in sorted(roster)}
    controls: dict[str, dict[str, Comparisons]] = {}

    def counter(group: str, window: str) -> Comparisons:
        return controls.setdefault(group, {}).setdefault(window, Comparisons())

    full: Probes = {day: {} for day in RETURNS}
    for (day, person), pair in readings.items():
        full[day][person] = []
        for epochs in pair:
            full[day][person].append(probe(model, epochs))
    runs = []
    stable = roster.copy()
    for gallery in galleries:
        visits, passed = verify(gallery, full)
        runs.append({"visits": visits, **totals(passed, roster)})
        stable &= passed

    print("Full returns", totals(stable, roster), flush=True)
    for (_, person), pair in readings.items():
        for epochs in pair:
            for label, part in windows(epochs):
                if label != "full":
                    counter("enrolled", label).add(person, probe(model, part), galleries)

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


if __name__ == "__main__":
    result = report()
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    print(OUTPUT, result["same_returns_every_run"])
    if wrong_person_signed(result):
        raise SystemExit("A wrong-person signature verified. Inspect the report.")
