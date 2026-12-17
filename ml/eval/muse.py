"""Sign offline challenges from future HEROIC visits against every enrolled vault."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes

from noha import muse_guard
from noha.muse import AGREEMENT, CUTOFF, MIN_CLEAN, WIDTH, MuseEncoder, public_model
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import heroic, muse
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "ml" / "models" / "muse-v1.json"
OUTPUT = ROOT / "ml" / "metrics" / "muse.local.json"
PEOPLE = tuple(range(1, 13))
RETURNS = (4, 5)
RUNS = 5


def protocol() -> dict:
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


def enroll(
    model: MuseEncoder | muse_guard.GuardedMuse, people: tuple[int, ...], *, paired: bool
) -> list[dict[int, Local]]:
    galleries: list[dict[int, Local]] = [{} for _ in range(RUNS)]
    captures = dict(zip(PEOPLE, muse.development(), strict=True)) if paired else {}
    for person in people:
        # The protocol requires complete enrollment. A failure stops the study.
        sessions = model.enroll(captures[person] if paired else muse.load(person, 2))
        for gallery in galleries:
            device = token_bytes(32)
            credential = Credential.enroll(sessions, device, profile=DayProfile(CUTOFF))
            gallery[person] = Local(device, credential.commitment, credential.sealed)
    return galleries


def verify(gallery: dict[int, Local], probes: dict) -> tuple[dict, set]:
    """Check B even when A failed. Neither phase can conceal an incorrect verification."""
    visits = {}
    verified = set()
    for day, readings in probes.items():
        current = {i: row.restore() if day == 5 else row for i, row in gallery.items()}
        hits = []
        slots = {}
        for k, slot in enumerate(("A", "B")):
            owners = set()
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


def totals(passed: set, roster: set) -> dict:
    return {
        "both_on_return_days": len(passed),
        "people_at_least_once": len({person for _, person in passed}),
        "people_every_available_day": len(PEOPLE) - len({p for _, p in roster - passed}),
        "people_both_days": len({p for d, p in passed if d == 4 and (5, p) in passed}),
    }


def guard_protocol() -> dict:
    return {
        "base": sha256(LOCK.read_bytes()).hexdigest(),
        "guard": sha256((ROOT / "services/neuro/noha/muse_guard.py").read_bytes()).hexdigest(),
        "max_residual": muse_guard.MAX_RESIDUAL,
        "min_support": muse_guard.MIN_SUPPORT,
        "control_split": "First 9 by sha256(noha/muse-v2/{person:02}) for development, remaining 18 for confirmation",
    }


def checked_model(guarded: bool) -> MuseEncoder | muse_guard.GuardedMuse:
    if json.loads(LOCK.read_text()) != protocol() or heroic.participants() != PEOPLE:
        raise ValueError("Restore the pinned Muse protocol and complete roster")
    if not guarded:
        return public_model()
    if json.loads(LOCK.with_name("muse-v2.json").read_text()) != guard_protocol():
        raise ValueError("Restore the pinned Muse signal guard")
    return muse_guard.public_model()


def report(*, paired: bool = False, guarded: bool = True) -> dict:
    spec = protocol()
    model = checked_model(guarded)
    if guarded:
        spec["guard"] = guard_protocol()
    galleries = enroll(model, PEOPLE, paired=paired)
    roster = {(d, i) for i in PEOPLE for d in RETURNS if len(heroic.days(i)) >= d}
    if [sum(day == d for day, _ in roster) for d in RETURNS] != [12, 8]:
        raise ValueError("Unexpected return roster")
    probes: dict = {day: {} for day in RETURNS}
    for day, i in sorted(roster):
        pair = []
        for x in muse.load(i, day):
            try:
                pair.append(model.probe(x))
            except ValueError as exc:
                if str(exc) not in (
                    "Insufficient clean Muse EEG",
                    "Inconsistent Muse signal",
                    "Outside Muse signal support",
                ):
                    raise
                pair.append(None)
        probes[day][i] = pair
    stable = roster.copy()
    runs = []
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--paired", action="store_true", help="Use two home visits for enrollment"
    )
    parser.add_argument(
        "--original",
        action="store_true",
        help="Reproduce the original study without the signal guard",
    )
    args = parser.parse_args()
    result = report(paired=args.paired, guarded=not args.original)
    stem = "muse-v1" if args.original else "muse"
    output = OUTPUT.with_name(stem + ("-paired" if args.paired else "") + ".local.json")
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
