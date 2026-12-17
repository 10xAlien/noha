"""Independent wrong-person controls. No signer, transfer, vault or ledger call."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from secrets import compare_digest, token_bytes

from noha.muse import CUTOFF
from noha.vault import projection
from noha.vault.drift import DayProfile

from data import ahn, muse
from ml.eval.muse import OUTPUT, PEOPLE, RUNS, checked_model, guard_protocol


def split(people: set[int]) -> set[int]:
    """All tasks for one person stay together."""
    return set(
        sorted(people, key=lambda i: sha256(f"noha/muse-v2/{i:02}".encode()).digest())[:9]
    )


def report(*, original: bool = False) -> dict:
    model = checked_model(not original)
    catalog = ahn.catalog()
    people = {p for p, _ in catalog}
    if len(catalog) != 102 or len(people) != 27:
        raise ValueError("Expected the complete independent Muse roster")
    dev = split(people)
    groups = {"development": dev, "confirmation": people - dev}
    sets = {}
    retained = {}
    for label, ids in groups.items():
        samples = []
        reasons = Counter()
        for person, task in catalog:
            if person not in ids:
                continue
            x = ahn.load(person, task)
            try:
                samples.append(model.probe(x))
            except ValueError as exc:
                if str(exc) not in (
                    "Insufficient clean Muse EEG",
                    "Inconsistent Muse signal",
                    "Outside Muse signal support",
                ):
                    raise
                reasons[str(exc)] += 1
        count = len(samples) + reasons.total()
        retained[label] = samples
        sets[label] = {
            "people": len(ids),
            "recordings": count,
            "early_rejections": dict(reasons),
            "comparisons_per_run": count * len(PEOPLE),
            "reaching_helper_per_run": len(samples) * len(PEOPLE),
            "recoveries": [],
        }
    sessions = [model.enroll(muse.load(i, 2)) for i in PEOPLE]
    for _ in range(RUNS):
        matched = Counter()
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
        for label in groups:
            sets[label]["recoveries"].append(matched[label])
    return {
        "dataset": "10.6084/m9.figshare.30162868.v1",
        "source_manifest_sha256": ahn.MANIFEST_SHA256,
        "guard": None if original else guard_protocol(),
        "scope": "Wrong-person controls only. Successful recovery requires the exact disposable random word.",
        "sets": sets,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--original", action="store_true", help="Measure the original unguarded encoder"
    )
    original = parser.parse_args().original
    results = report(original=original)
    stem = "muse-v1" if original else "muse"
    OUTPUT.with_name(stem + "-controls.local.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
    print(results["sets"])
    if any(sum(group["recoveries"]) for group in results["sets"].values()):
        raise SystemExit("A wrong-person probe recovered a gate word.")
