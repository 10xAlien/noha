"""Check paired Muse calibration, three-block support and shifted EEG excerpts."""

import json
from collections.abc import Iterator
from dataclasses import asdict
from hashlib import sha256
from secrets import token_bytes
from typing import Any

from noha.encoder import Matrix
from noha.muse_consensus import ConsensusMuse
from noha.muse_v3_1 import CUTOFF, MIN_PROBE, QuorumMuse
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import ahn, heroic, muse, muse_capture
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
from ml.eval.muse_v4 import Comparisons, wrong_person_signed
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

MANIFEST = LOCK.with_name("muse-v3.1.json")
OUTPUT = ROOT / "ml" / "metrics" / "muse-v3.1.local.json"


def protocol() -> dict[str, object]:
    return {
        "fit": [2, 3],
        "enroll": 2,
        "evaluate": list(RETURNS),
        "restore_before": 5,
        "runs": RUNS,
        "sealed_cutoff": CUTOFF,
        "minimum_clean_epochs": MIN_PROBE,
        "controls": [12, 24, 32, MIN_PROBE, 48],
        "dataset_sha256": heroic.SHA256,
        "source_manifest_sha256": ahn.MANIFEST_SHA256,
        "sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "ml/models/muse-v3.json",
                "services/neuro/noha/muse_v3_1.py",
                "ml/eval/muse_v3_1.py",
                "ml/eval/muse_v4.py",
                "ml/eval/muse.py",
                "ml/eval/muse_controls.py",
            )
        },
    }


def windows(epochs: Matrix) -> Iterator[tuple[str, Matrix]]:
    """One challenge per distinct start at each width, including the old 12-epoch floor."""
    yield "full", epochs
    for width in (12, 24, 32, MIN_PROBE, 48):
        delta = len(epochs) - width
        if delta <= 0:
            continue
        for start in dict.fromkeys((0, delta, delta // 2)):
            yield f"{width}_epochs", epochs[start : start + width]


def issue(sessions: Matrix) -> Local:
    device = token_bytes(32)
    credential = Credential.enroll(sessions, device, profile=DayProfile(CUTOFF))
    row = Local(device, credential.commitment, credential.sealed)
    if not recover_probe(row.reopen(), row.device, sessions[0]):
        raise RuntimeError("Positive signature control failed")
    return row


def report() -> dict[str, Any]:
    if json.loads(MANIFEST.read_text()) != protocol():
        raise ValueError("Restore the pinned Muse quorum protocol")
    Version.CONSENSUS.check()
    development = dict(zip(PEOPLE, muse.development(), strict=True))
    pairs = {p: muse_capture.load(p, 2) for p in PEOPLE}
    roster = {(day, i) for i in PEOPLE for day in RETURNS if len(heroic.days(i)) >= day}
    if [sum(d == day for d, _ in roster) for day in RETURNS] != [12, 8]:
        raise ValueError("Unexpected return roster")
    readings = {(d, i): muse_capture.load(i, d) for d, i in sorted(roster)}
    catalog = ahn.catalog()
    if len(catalog) != 102 or len({p for p, _ in catalog}) != 27:
        raise ValueError("Unexpected external control roster")
    dev = split({p for p, _ in catalog})
    controls: dict[str, dict[str, Comparisons]] = {}
    runs = []
    stable = roster.copy()
    for excluded in (None, *PEOPLE):
        remaining = [i for i in PEOPLE if i != excluded]
        model = QuorumMuse(ConsensusMuse.fit([development[i] for i in remaining]))
        full: Probes = {day: {} for day in RETURNS}
        challenges: list[tuple[str, str, int | None, Matrix | None]] = []
        for (day, person), pair in readings.items():
            if excluded is not None and person != excluded:
                continue
            full[day][person] = []
            for epochs in pair:
                for label, part in windows(epochs):
                    sample = probe(model, part)
                    if excluded is not None:
                        challenges.append(("omitted", label, None, sample))
                    elif label == "full":
                        full[day][person].append(sample)
                    else:
                        challenges.append(("enrolled", label, person, sample))
        if excluded is None:
            for person, task in catalog:
                group = "external_development" if person in dev else "external_confirmation"
                for label, part in windows(ahn.load(person, task)):
                    challenges.append((group, label, None, probe(model, part)))
        galleries = []
        if excluded is None or any(x is not None for _, _, _, x in challenges):
            sessions = {i: model.enroll(pairs[i]) for i in remaining}
            galleries = [{i: issue(x) for i, x in sessions.items()} for _ in range(RUNS)]
        if excluded is None:
            for gallery in galleries:
                visits, passed = verify(gallery, full)
                runs.append({"visits": visits, **totals(passed, roster)})
                stable &= passed
            print("Verified full returns", totals(stable, roster), flush=True)
        for group, label, target, sample in challenges:
            counter = controls.setdefault(group, {}).setdefault(label, Comparisons())
            counter.add(target, sample, galleries, len(remaining))

    return {
        "dataset": "HEROIC Muse 2 + Ahn Muse 2 controls",
        "scope": "Five offline credential sets with disjoint temporal support. No payments.",
        "protocol": protocol(),
        "enrolled": len(pairs),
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
