"""Offline Muse v4.2 evaluation. Use --stress development or --stress confirmation
to audit every contiguous clean window. Add --verify to challenge flagged pairs.
"""

import argparse
import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes
from typing import Any

import numpy as np
from noha.encoder import Matrix, normalize
from noha.muse_v4_2 import CUTOFF, MIN_CLEAN, OneDayMuse
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import ahn, heroic, muse_single
from ml.eval import muse_v4_1
from ml.eval import muse_v4_stress as stress
from ml.eval.muse import PEOPLE, RETURNS, ROOT, RUNS, Probes, totals, verify
from ml.eval.muse_controls import split
from ml.eval.muse_v4 import Comparisons, windows, wrong_person_signed
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

MANIFEST = muse_v4_1.MANIFEST.with_name("muse-v4.2.json")
OUTPUT = ROOT / "ml" / "metrics" / "muse-v4.2.local.json"
type Captures = dict[int, tuple[Matrix, Matrix]]
type Slots = dict[tuple[int, int], tuple[Matrix, Matrix]]


def protocol() -> dict[str, object]:
    return {
        **muse_v4_1.protocol(),
        "sealed_cutoff": CUTOFF,
        "minimum_clean_epochs": MIN_CLEAN,
        "stress_above_cosine": stress.SCREEN,
        "sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "ml/models/muse-v4.1.json",
                "services/neuro/noha/muse_v4_2.py",
                "ml/eval/muse_v4_2.py",
                "ml/eval/muse_v4_stress.py",
            )
        },
    }


def check() -> None:
    if json.loads(MANIFEST.read_text()) != protocol() or MIN_CLEAN != stress.MIN_CLEAN:
        raise ValueError("Restore the pinned Muse v4.2 protocol")
    muse_v4_1.check()


def issue(sessions: Matrix) -> Local:
    device = token_bytes(32)
    credential = Credential.enroll(sessions, device, profile=DayProfile(CUTOFF))
    row = Local(device, credential.commitment, credential.sealed)
    if not recover_probe(row.reopen(), row.device, sessions[0]):
        raise RuntimeError("Positive signature control failed")
    return row


def _recordings(days: tuple[int, ...]) -> tuple[Captures, Slots]:
    check()
    with heroic._source() as (archive, visits):  # pyright: ignore[reportPrivateUsage]
        if len(visits) != len(PEOPLE):
            raise ValueError("Unexpected HEROIC roster")
        enrollment = {i: muse_single.read(archive, visits[i - 1][1].path) for i in PEOPLE}
        readings = {
            (day, i): muse_single.read(archive, visits[i - 1][day - 1].path)
            for day in days
            for i in PEOPLE
            if day <= len(visits[i - 1])
        }
    if any(sum(d == day for d, _ in readings) != (8 if day == 5 else 12) for day in days):
        raise ValueError("Unexpected HEROIC return roster")
    return enrollment, readings


def _external() -> dict[tuple[int, str], bool]:
    catalog = ahn.catalog()
    people = {p for p, _ in catalog}
    if len(catalog) != 102 or len(people) != 27:
        raise ValueError("Incomplete external roster")
    dev = split(people)
    return {key: key[0] in dev for key in catalog}


def _probe(model: OneDayMuse, epochs: Matrix) -> Matrix | None:
    try:
        return model.probe(epochs)
    except ValueError as exc:
        if str(exc) not in ("Insufficient clean Muse EEG", "Outside Muse signal support"):
            raise
        return None


@dataclass
class Gallery:
    """Use the shared slice scanner with v4.2 inference and v4.2 sealed credentials."""

    model: OneDayMuse
    sessions: dict[int, Matrix]
    centers: Matrix

    @classmethod
    def fit(cls, enrollment: Captures) -> "Gallery":
        model = OneDayMuse.fit(list(enrollment.values()))
        sessions = {i: model.enroll(pair) for i, pair in enrollment.items()}
        centers = normalize(np.stack([pair.mean(axis=0) for pair in sessions.values()]))
        return cls(model, sessions, centers)

    def issue_runs(self) -> list[dict[int, Local]]:
        return [{i: issue(pair) for i, pair in self.sessions.items()} for _ in range(RUNS)]

    def compare(
        self, sample: Matrix, owner: int | None, counts: stress.Counts, verify: bool
    ) -> None:
        counts.accepted_windows += 1
        for person, value in zip(self.sessions, self.centers @ sample, strict=True):
            if person == owner:
                continue
            if not np.isfinite(value):
                raise ValueError("Invalid cosine")
            counts.scored_pairs += 1
            if counts.maximum_other_cosine is None or value > counts.maximum_other_cosine:
                counts.maximum_other_cosine = float(value)
            if value <= stress.SCREEN:
                continue
            counts.flagged_pairs += 1
            if verify:
                for run in range(RUNS):
                    row = issue(self.sessions[person])
                    counts.challenges += 1
                    counts.other_signatures[run] += int(
                        recover_probe(row.reopen(), row.device, sample)
                    )


def report() -> dict[str, Any]:
    enrollment, readings = _recordings(RETURNS)
    primary = Gallery.fit(enrollment)
    galleries = primary.issue_runs()
    full: Probes = {day: {} for day in RETURNS}
    for (day, person), pair in readings.items():
        full[day][person] = [_probe(primary.model, epochs) for epochs in pair]
    runs: list[dict[str, object]] = []
    roster = set(readings)
    stable = roster.copy()
    for gallery in galleries:
        visits, passed = verify(gallery, full)
        runs.append({"visits": visits, **totals(passed, roster)})
        stable &= passed

    controls: dict[str, dict[str, Comparisons]] = {}

    def counter(group: str, window: str) -> Comparisons:
        return controls.setdefault(group, {}).setdefault(window, Comparisons())

    for (_, person), pair in readings.items():
        for epochs in pair:
            for label, part in windows(epochs):
                if label != "full":
                    counter("enrolled", label).add(
                        person, _probe(primary.model, part), galleries
                    )

    for key, development in _external().items():
        group = "external_development" if development else "external_confirmation"
        for label, part in windows(ahn.load(*key)):
            counter(group, label).add(None, _probe(primary.model, part), galleries)

    for excluded in PEOPLE:
        reduced = Gallery.fit({i: pair for i, pair in enrollment.items() if i != excluded})
        samples = [
            (label, _probe(reduced.model, part))
            for (_, person), pair in readings.items()
            if person == excluded
            for epochs in pair
            for label, part in windows(epochs)
        ]
        # Retain all refusals and skip issuance only when no probe reaches recovery.
        omitted = reduced.issue_runs() if any(x is not None for _, x in samples) else []
        for label, sample in samples:
            counter("omitted", label).add(None, sample, omitted, len(reduced.sessions))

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


def scan(
    epochs: Matrix,
    groups: list[tuple[Gallery, int | None, stress.Counts]],
    verify_flagged: bool,
) -> None:
    # The pinned scanner accepts the v4.1 class by name. Both galleries implement
    # the same interface, with issuance and model selection owned by each version.
    stress.scan(epochs, groups, verify_flagged)  # pyright: ignore[reportArgumentType]


def stress_report(development: bool, verify_flagged: bool) -> dict[str, Any]:
    days = (1, 3) if development else RETURNS
    enrollment, readings = _recordings(days)
    primary = Gallery.fit(enrollment)
    known, omitted, external = stress.Counts(), stress.Counts(), stress.Counts()
    for excluded in PEOPLE:
        reduced = Gallery.fit({i: pair for i, pair in enrollment.items() if i != excluded})
        for (_, person), pair in readings.items():
            if person == excluded:
                for epochs in pair:
                    scan(
                        epochs,
                        [(primary, person, known), (reduced, None, omitted)],
                        verify_flagged,
                    )
    if known.windows != omitted.windows or known.slots != 2 * len(readings):
        raise ValueError("Unexpected return inventory")
    for key, in_dev in _external().items():
        if development == in_dev:
            scan(ahn.load(*key), [(primary, None, external)], verify_flagged)
    return {
        "scope": "Every contiguous clean slice per slot. Windows overlap. No payments.",
        "split": "development" if development else "confirmation",
        "days": days,
        "manifest_sha256": sha256(MANIFEST.read_bytes()).hexdigest(),
        "evaluator_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "minimum_epochs": MIN_CLEAN,
        "verify_above_cosine": stress.SCREEN,
        "challenges_per_flagged_pair": RUNS if verify_flagged else 0,
        "groups": {
            "enrolled": asdict(known),
            "omitted": asdict(omitted),
            "external": asdict(external),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress", choices=["development", "confirmation"])
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.stress:
        result = stress_report(args.stress == "development", args.verify)
        print(json.dumps(result, indent=2))
        if any(any(group["other_signatures"]) for group in result["groups"].values()):
            raise SystemExit("A wrong-person signature verified.")
    else:
        if args.verify:
            parser.error("--verify applies only to --stress")
        result = report()
        OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
        print(OUTPUT, result["same_returns_every_run"])
        if wrong_person_signed(result):
            raise SystemExit("A wrong-person signature verified. Inspect the report.")
