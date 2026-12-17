"""Independent Muse wrong-person controls using offline challenges in v3."""

import json
from collections import Counter
from hashlib import sha256
from secrets import compare_digest, token_bytes
from typing import Any

from noha.encoder import Matrix
from noha.muse import CUTOFF
from noha.vault import projection
from noha.vault.drift import DayProfile

from data import ahn
from ml.eval.muse import PEOPLE, RUNS, Version, issue, parse_study, probe
from ml.eval.recovery import recover_probe


def split(people: set[int]) -> set[int]:
    """All tasks for one person stay together."""
    return set(
        sorted(people, key=lambda i: sha256(f"noha/muse-v2/{i:02}".encode()).digest())[:9]
    )


def signatures(sessions: list[Matrix], retained: dict[str, list[Matrix]]) -> Counter[str]:
    """Verify the signer for every fresh credential, even if no external probe survives."""
    matched: Counter[str] = Counter()
    for owner in sessions:
        row = issue(Version.CONSENSUS, owner)
        if not recover_probe(row.reopen(), row.device, owner[0]):
            raise RuntimeError("Enrollment signature control failed")
        for label, samples in retained.items():
            for sample in samples:
                matched[label] += int(recover_probe(row.reopen(), row.device, sample))
    return matched


def recoveries(sessions: list[Matrix], retained: dict[str, list[Matrix]]) -> Counter[str]:
    """Reproduce the disposable gate-word comparison in the archived studies."""
    matched: Counter[str] = Counter()
    for owner in sessions:
        secret = bytearray(token_bytes(32))
        try:
            helper = projection.commit(owner, secret, profile=DayProfile(CUTOFF))
            positive = projection.recover(helper, owner[0])
            if not compare_digest(positive, secret):
                raise RuntimeError("Enrollment control failed")
            positive[:] = bytes(32)
            for label, samples in retained.items():
                for sample in samples:
                    try:
                        word = projection.recover(helper, sample)
                    except ValueError as exc:
                        if str(exc) not in (
                            "Unable to recover gate secret",
                            "Ambiguous simplex symbol",
                        ):
                            raise
                        continue
                    matched[label] += int(compare_digest(word, secret))
                    word[:] = bytes(32)
        finally:
            secret[:] = bytes(32)
    return matched


def report(version: Version = Version.CONSENSUS) -> dict[str, Any]:
    model = version.checked_model()
    catalog = ahn.catalog()
    people = {p for p, _ in catalog}
    if len(catalog) != 102 or len(people) != 27:
        raise ValueError("Expected the complete independent Muse roster")
    dev = split(people)
    groups = {"development": dev, "confirmation": people - dev}
    signing = version is Version.CONSENSUS
    reached = "reaching_gate_per_run" if signing else "reaching_helper_per_run"
    metric = "other_verified" if signing else "recoveries"
    sets: dict[str, dict[str, Any]] = {}
    retained: dict[str, list[Matrix]] = {}
    for label, ids in groups.items():
        samples: list[Matrix] = []
        reasons: Counter[str] = Counter()
        for person, task in catalog:
            if person not in ids:
                continue
            sample = probe(model, ahn.load(person, task), reasons)
            if sample is not None:
                samples.append(sample)
        count = len(samples) + reasons.total()
        retained[label] = samples
        sets[label] = {
            "people": len(ids),
            "recordings": count,
            "early_rejections": dict(reasons),
            "comparisons_per_run": count * len(PEOPLE),
            reached: len(samples) * len(PEOPLE),
            metric: [],
        }
    sessions = [model.enroll(version.load(i, 2)) for i in PEOPLE]
    for _ in range(RUNS):
        matched = signatures(sessions, retained) if signing else recoveries(sessions, retained)
        for label in groups:
            sets[label][metric].append(matched[label])
    return {
        "dataset": "10.6084/m9.figshare.30162868.v1",
        "source_manifest_sha256": ahn.MANIFEST_SHA256,
        **version.control_protocol(),
        **({"positive_signatures_per_run": len(sessions)} if signing else {}),
        "scope": (
            "Wrong-person controls on the same external recordings. Each fresh signer "
            "first verifies an offline challenge using its first enrollment embedding."
            if signing
            else "Wrong-person controls only. Successful recovery requires the exact disposable random word."
        ),
        "sets": sets,
    }


if __name__ == "__main__":
    study, _ = parse_study(__doc__)
    results = report(study)
    study.output("-controls").write_text(json.dumps(results, indent=2) + "\n")
    print(results["sets"])
    key = "other_verified" if study is Version.CONSENSUS else "recoveries"
    if any(sum(group[key]) for group in results["sets"].values()):
        raise SystemExit("A wrong-person probe passed. Inspect the complete report.")
