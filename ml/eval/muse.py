"""Sign offline challenges from future HEROIC visits against every enrolled vault."""

import argparse
import json
from collections import Counter
from enum import Enum
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes
from typing import Any

from noha import muse_consensus, muse_guard
from noha.encoder import Matrix
from noha.muse import AGREEMENT, CUTOFF, MIN_CLEAN, WIDTH, MuseEncoder, public_model
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import ahn, heroic, muse, muse_capture
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "ml" / "models" / "muse-v1.json"
OUTPUT = ROOT / "ml" / "metrics" / "muse.local.json"
PEOPLE = tuple(range(1, 13))
RETURNS = (4, 5)
RUNS = 5

type Model = MuseEncoder | muse_guard.GuardedMuse | muse_consensus.ConsensusMuse
type Probes = dict[int, dict[int, list[Matrix | None]]]
type Roster = set[tuple[int, int]]


def protocol() -> dict[str, object]:
    return {
        "dataset_sha256": heroic.SHA256,
        "development": [1, 2, 3],
        "fit": [2, 3],
        "enroll": 2,
        "evaluate": list(RETURNS),
        "restore_before": 5,
        "runs": RUNS,
        "width": WIDTH,
        "minimum_clean_epochs": MIN_CLEAN,
        "minimum_agreement": AGREEMENT,
        "sealed_cutoff": CUTOFF,
        "sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "data/heroic.py",
                "data/muse.py",
                "services/neuro/noha/muse.py",
                "services/neuro/noha/vault/drift.py",
            )
        },
    }


def guard_protocol() -> dict[str, object]:
    return {
        "base": sha256(LOCK.read_bytes()).hexdigest(),
        "guard": sha256((ROOT / "services/neuro/noha/muse_guard.py").read_bytes()).hexdigest(),
        "max_residual": muse_guard.MAX_RESIDUAL,
        "min_support": muse_guard.MIN_SUPPORT,
        "control_split": "First 9 by sha256(noha/muse-v2/{person:02}) for development, remaining 18 for confirmation",
    }


def consensus_protocol() -> dict[str, object]:
    """Bind the new capture and encoder to both archived studies and the control set."""
    return {
        "dataset_sha256": heroic.SHA256,
        "fit": [2, 3],
        "enroll": 2,
        "evaluate": list(RETURNS),
        "restore_before": 5,
        "runs": RUNS,
        "width": WIDTH,
        "minimum_clean_epochs": muse_capture.MIN_CLEAN,
        "minimum_agreement": AGREEMENT,
        "sealed_cutoff": muse_consensus.CUTOFF,
        "control_split": guard_protocol()["control_split"],
        "source_manifest_sha256": ahn.MANIFEST_SHA256,
        "sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "ml/models/muse-v1.json",
                "ml/models/muse-v2.json",
                "data/ahn.py",
                "data/muse_capture.py",
                "services/neuro/noha/muse_consensus.py",
            )
        },
    }


class Version(Enum):
    """Each archived study keeps its capture, cutoff and report filename together."""

    ORIGINAL = "muse-v1"
    PREVIOUS = "muse"
    CONSENSUS = "muse-v3"

    def check(self) -> None:
        if json.loads(LOCK.read_text()) != protocol():
            raise ValueError("Restore the pinned Muse protocol")
        if self is not Version.ORIGINAL and (
            json.loads(LOCK.with_name("muse-v2.json").read_text()) != guard_protocol()
        ):
            raise ValueError("Restore the pinned Muse signal guard")
        if self is Version.CONSENSUS and (
            json.loads(LOCK.with_name("muse-v3.json").read_text()) != consensus_protocol()
        ):
            raise ValueError("Restore the pinned Muse consensus model")
        if heroic.participants() != PEOPLE:
            raise ValueError("Expected the complete Muse roster")

    def checked_model(self) -> Model:
        self.check()
        if self is Version.CONSENSUS:
            return muse_consensus.public_model()
        return muse_guard.public_model() if self is Version.PREVIOUS else public_model()

    def control_protocol(self) -> dict[str, object]:
        if self is Version.CONSENSUS:
            return {"protocol": consensus_protocol()}
        return {"guard": guard_protocol() if self is Version.PREVIOUS else None}

    def load(self, person: int, visit: int) -> tuple[Matrix, Matrix]:
        if self is Version.CONSENSUS:
            return muse_capture.load(person, visit)
        return muse.load(person, visit)

    def output(self, suffix: str = "") -> Path:
        return OUTPUT.with_name(f"{self.value}{suffix}.local.json")


def parse_study(
    description: str | None, *, allow_paired: bool = False, argv: list[str] | None = None
) -> tuple[Version, bool]:
    parser = argparse.ArgumentParser(description=description)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--original", action="store_true", help="Use the unguarded v1 study")
    choice.add_argument("--previous", action="store_true", help="Use the guarded v2 study")
    if allow_paired:
        parser.add_argument("--paired", action="store_true", help="Enroll on visits 2 and 3")
    args = parser.parse_args(argv)
    paired = allow_paired and bool(args.paired)
    if args.original:
        return Version.ORIGINAL, paired
    return (Version.PREVIOUS if args.previous or paired else Version.CONSENSUS), paired


def probe(model: Model, x: Matrix, reasons: Counter[str] | None = None) -> Matrix | None:
    try:
        return model.probe(x)
    except ValueError as exc:
        if str(exc) not in (
            "Insufficient clean Muse EEG",
            "Inconsistent Muse signal",
            "Outside Muse signal support",
        ):
            raise
        if reasons is not None:
            reasons[str(exc)] += 1
        return None


def issue(version: Version, sessions: Matrix) -> Local:
    device = token_bytes(32)
    cutoff = muse_consensus.CUTOFF if version is Version.CONSENSUS else CUTOFF
    credential = Credential.enroll(sessions, device, profile=DayProfile(cutoff))
    return Local(device, credential.commitment, credential.sealed)


def enroll(
    version: Version, model: Model, people: tuple[int, ...], *, paired: bool = False
) -> list[dict[int, Local]]:
    if paired and version is Version.CONSENSUS:
        raise ValueError("Consensus enrollment uses visit 2 only")
    galleries: list[dict[int, Local]] = [{} for _ in range(RUNS)]
    captures = dict(zip(PEOPLE, muse.development(), strict=True)) if paired else {}
    for person in people:
        # The protocol requires complete enrollment. A failure stops the study.
        sessions = model.enroll(captures[person] if paired else version.load(person, 2))
        for gallery in galleries:
            gallery[person] = issue(version, sessions)
    return galleries


def verify(gallery: dict[int, Local], probes: Probes) -> tuple[dict[str, Any], Roster]:
    """Check B even when A failed. Neither phase can conceal an incorrect verification."""
    visits: dict[str, Any] = {}
    verified: Roster = set()
    for day, readings in probes.items():
        current = {i: row.restore() if day == 5 else row for i, row in gallery.items()}
        hits: list[set[int]] = []
        slots: dict[str, dict[str, int]] = {}
        for k, slot in enumerate(("A", "B")):
            owners: set[int] = set()
            different = refused = 0
            for person, pair in readings.items():
                sample = pair[k]
                if sample is None:
                    refused += 1
                    continue
                for owner, row in current.items():
                    if recover_probe(row.reopen(), row.device, sample):
                        if person == owner:
                            owners.add(person)
                        else:
                            different += 1
            hits.append(owners)
            slots[slot] = {
                "owner_verified": len(owners),
                "owner_attempts": len(readings),
                "owner_rejected_before_gate": refused,
                "other_verified": different,
                "other_attempts": len(readings) * (len(current) - 1),
                "other_rejected_before_gate": refused * (len(current) - 1),
            }
        both = hits[0] & hits[1]
        verified.update((day, person) for person in both)
        visits[str(day)] = {"readings": slots, "both": len(both)}
    return visits, verified


def totals(passed: Roster, roster: Roster) -> dict[str, int]:
    return {
        "both_on_return_days": len(passed),
        "people_at_least_once": len({person for _, person in passed}),
        "people_every_available_day": len(PEOPLE) - len({p for _, p in roster - passed}),
        "people_both_days": len({p for d, p in passed if d == 4 and (5, p) in passed}),
    }


def report(*, paired: bool = False, version: Version | None = None) -> dict[str, Any]:
    version = version or (Version.PREVIOUS if paired else Version.CONSENSUS)
    model = version.checked_model()
    spec = consensus_protocol() if version is Version.CONSENSUS else protocol()
    if version is Version.PREVIOUS:
        spec["guard"] = guard_protocol()
    galleries = enroll(version, model, PEOPLE, paired=paired)
    roster = {(d, i) for i in PEOPLE for d in RETURNS if len(heroic.days(i)) >= d}
    if [sum(day == d for day, _ in roster) for d in RETURNS] != [12, 8]:
        raise ValueError("Unexpected return roster")
    probes: Probes = {day: {} for day in RETURNS}
    for day, i in sorted(roster):
        probes[day][i] = [probe(model, x) for x in version.load(i, day)]
    stable = roster.copy()
    runs: list[dict[str, object]] = []
    for gallery in galleries:
        visits, passed = verify(gallery, probes)
        runs.append({"visits": visits, **totals(passed, roster)})
        stable &= passed
    scope = "Same cohort, later dates. Offline signature challenges only."
    if paired:
        spec["enroll"] = [2, 3]
        scope = (
            "Exploratory two-day enrollment on the same future dates "
            "with the frozen encoder and unchanged cutoff"
        )
    return {
        "dataset": "HEROIC Muse 2",
        "scope": scope,
        "protocol": spec,
        "enrolled": len(PEOPLE),
        "return_days": len(roster),
        "runs": runs,
        "same_returns_every_run": totals(stable, roster),
    }


if __name__ == "__main__":
    study, paired = parse_study(__doc__, allow_paired=True)
    result = report(paired=paired, version=study)
    output = study.output("-paired" if paired else "")
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(output)
    print(result["same_returns_every_run"])
    if any(
        reading["other_verified"]
        for run in result["runs"]
        for visit in run["visits"].values()
        for reading in visit["readings"].values()
    ):
        raise SystemExit("An incorrect signature verified. Inspect the complete report.")
