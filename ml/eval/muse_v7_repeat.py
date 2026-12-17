"""Verify four disjoint challenges on two dates against a single enrollment commitment."""

import json
from datetime import date
from hashlib import sha256
from pathlib import Path

from ml.eval import muse_v7 as study


def evaluate(visits: study.Visits, dates: dict[tuple[int, int], date]):
    people = sorted({i for i, d in visits if d == 2} & {i for i, d in visits if d == 3})
    distinct = [i for i in people if dates[i, 2] != dates[i, 3]]
    enrolled = study._models(visits, 1, lambda i: study._panel(visits, i))
    models = {i: enrolled[i] for i in people if i in enrolled}
    eligible = [
        i
        for i in distinct
        if i in models and all(row is not None for d in [2, 3] for row in visits[i, d])
    ]
    checks = study._screen(models, study._subset(visits, [2, 3]))
    if checks["replay_matches"]:
        raise ValueError("Refusing repeated challenges after a wrong-person match")
    vectors = {i: m.enroll() for i, m in models.items()}
    probes = {
        i: [
            models[i].attempt(row)
            for day in sorted([2, 3], key=lambda day: dates[i, day])
            for row in visits[i, day]
        ]
        for i in eligible
    }
    runs = []
    stable = set(eligible)
    for _ in range(study.RUNS):
        passed = set()
        for i in eligible:
            signer = study.issue(vectors[i], study.model.CUTOFF)
            original = signer.commitment
            for n, vector in enumerate(probes[i]):
                if vector is None:
                    break
                if n == 2:
                    signer = signer.restore()
                if signer.commitment != original:
                    raise ValueError("Changed signer across dates")
                if not study.recover_probe(signer.reopen(), signer.device, vector):
                    break
            else:
                passed.add(i)
        runs.append(len(passed))
        stable &= passed
    return {
        "scope": "Lab 1 enrollment, two distinct return dates, four fresh challenges and a backup restore between dates. All UNIVERSE results are exploratory.",
        "manifest_sha256": sha256(study.MANIFEST.read_bytes()).hexdigest(),
        "evaluator_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "people_with_two_visits": len(people),
        "enrolled": len(models),
        "distinct_dates": len(distinct),
        "eligible": len(eligible),
        "stable_people": len(stable),
        "verified_every_run": sorted(stable),
        "return_day_offsets": {
            str(i): sorted((dates[i, d] - dates[i, 1]).days for d in [2, 3])
            for i in sorted(stable)
        },
        "wrong_usable": checks["wrong_usable"],
        "wrong_matches": checks["replay_matches"],
        "verified_per_run": runs,
    }


def report():
    if json.loads(study.MANIFEST.read_bytes()) != study.protocol():
        raise ValueError("Restore the pinned Muse v7 protocol")
    return evaluate(*study._universe())


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
