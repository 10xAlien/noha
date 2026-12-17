"""Measure signatures from 48 seconds of clean epochs at either end of a longer read."""

import json
from collections.abc import Iterator
from typing import Any

from noha.encoder import Matrix

from data import ahn, heroic, muse_capture
from ml.eval.muse import PEOPLE, RETURNS, RUNS, Version, issue, probe
from ml.eval.recovery import recover_probe

_PROFILE = Version.CONSENSUS


def excerpts(epochs: Matrix) -> Iterator[Matrix]:
    """Skip readings already at the minimum. The two excerpts can overlap."""
    n = muse_capture.MIN_CLEAN
    if len(epochs) > n:
        yield epochs[:n]
        yield epochs[-n:]


def readings() -> Iterator[tuple[int | None, Matrix]]:
    for person in PEOPLE:
        for visit in RETURNS:
            if len(heroic.days(person)) >= visit:
                for x in _PROFILE.load(person, visit):
                    yield person, x
    for person, task in ahn.catalog():
        yield None, ahn.load(person, task)


def report() -> dict[str, Any]:
    model = _PROFILE.checked_model()
    sessions = {i: model.enroll(_PROFILE.load(i, 2)) for i in PEOPLE}
    retained: list[tuple[int | None, Matrix]] = []
    counts = {"later": 0, "external": 0}
    for owner, epochs in readings():
        for excerpt in excerpts(epochs):
            counts["external" if owner is None else "later"] += 1
            sample = probe(model, excerpt)
            if sample is not None:
                retained.append((owner, sample))
    if counts != {"later": 70, "external": 198}:
        raise ValueError("Unexpected Muse excerpt roster")

    runs: list[dict[str, int]] = []
    for _ in range(RUNS):
        gallery = {i: issue(_PROFILE, session) for i, session in sessions.items()}
        hits = {"owner": 0, "other": 0, "external": 0}
        for owner, sample in retained:
            for i, row in gallery.items():
                if recover_probe(row.reopen(), row.device, sample):
                    key = "external" if owner is None else "owner" if i == owner else "other"
                    hits[key] += 1
        runs.append(hits)
    n = len(PEOPLE)
    return {
        "scope": "First and last 12 clean epochs from each longer reading. Excerpts can overlap. Offline challenges only.",
        **_PROFILE.control_protocol(),
        "excerpts": counts,
        "reaching_gate": {
            "later": sum(i is not None for i, _ in retained),
            "external": sum(i is None for i, _ in retained),
        },
        "attempts_per_run": {
            "owner": counts["later"],
            "other": counts["later"] * (n - 1),
            "external": counts["external"] * n,
        },
        "verified": runs,
    }


if __name__ == "__main__":
    result = report()
    _PROFILE.output("-short").write_text(json.dumps(result, indent=2) + "\n")
    print(result["attempts_per_run"], result["verified"])
    if any(run["other"] or run["external"] for run in result["verified"]):
        raise SystemExit("A wrong-person excerpt verified.")
