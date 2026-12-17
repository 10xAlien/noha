"""Local Muse S signing study. All first-day fits precede all return recordings."""

import json
from collections import Counter
from hashlib import sha256
from itertools import batched
from typing import Any

import numpy as np
from noha import muse_v6 as v6
from noha.encoder import Matrix

from data import universe, universe_wild
from ml.eval import muse_v5, wearable_dates
from ml.eval.muse import ROOT, RUNS
from ml.eval.muse_independent import issue
from ml.eval.recovery import recover_probe

MANIFEST = ROOT / "ml/models/muse-v6.json"
LAST_DEV = 111
type Pair = tuple[v6.Reading, v6.Reading]
type Probes = dict[tuple[int, int], v6.Reading | None]


def protocol():
    muse_v5.check()
    model = json.loads(MANIFEST.read_bytes())
    if (
        model["last_development_id"] != LAST_DEV
        or model["minimum_clean_epochs"] != v6.MIN_CLEAN
        or model["sealed_cutoff"] != v6.CUTOFF
        or model["runs"] != RUNS
        or any(
            sha256((ROOT / name).read_bytes()).hexdigest() != sig
            for name, sig in model["sha256"].items()
        )
    ):
        raise ValueError("Restore the frozen Muse S encoder and source protocols")
    return model


def _read(pin, seen):
    raw = (
        universe_wild._local(pin)
        if "Wild" in pin.file or pin.person == "UN_112"
        else universe._local(pin)
    )
    cap = universe._capture(raw, extended=True)
    record = wearable_dates.Recording(pin.person, cap.start, pin.file)
    blocks = wearable_dates._capture([record], lambda _: cap.readings(True), seen)
    return cap.start.date(), tuple(
        v6.describe(x) if len(x) >= v6.MIN_CLEAN else None for x in blocks
    )


def _encode(model, row, *, individual=False):
    if row is None:
        return None
    try:
        return model.encode(row, individual=individual)
    except ValueError as e:
        if str(e) != "Outside Muse signal support":
            raise
        return None


def _fit(rows: dict[int, Pair]):
    return v6.OneDayMuse.calibrate(list(rows.values()))


def _session(model: v6.OneDayMuse, reads: Pair) -> Matrix:
    return np.stack([model.encode(x, enrollment=True) for x in reads])


def _omitted(models, probes):
    counts = Counter(comparisons=0, matches=0)
    for (person, _), row in probes.items():
        if row is None or person not in models:
            continue
        model = models[person]
        counts["comparisons"] += len(model.directions)
        counts["matches"] += int(_encode(model, row) is not None)
    return dict(counts)


def _single(models, probes):
    # This is a pre-signing screen, never an alternative route into a cohort credential.
    counts = Counter(comparisons=0, matches=0, owner_comparisons=0, owner_matches=0, both=0)
    for owner, model in models.items():
        hits = 0
        for (person, _), row in probes.items():
            if row is None:
                continue
            x = _encode(model, row, individual=True)
            # Only the final row represents the claimant. All other directions are public references.
            accepts = (
                x is not None
                and int((model.directions @ x).argmax()) == len(model.directions) - 1
            )
            key = "owner_" if person == owner else ""
            counts[key + "comparisons"] += 1
            counts[key + "matches"] += int(accepts)
            hits += int(person == owner and accepts)
        counts["both"] += int(hits == 2)
    return dict(counts)


def _sign(gallery, encoded):
    passed = {p for p, _ in encoded}
    readings = {}
    for slot, name in enumerate(("A", "B")):
        if slot:
            gallery = {i: row.restore() for i, row in gallery.items()}
        count = Counter(
            {
                f"{who}_{stat}": 0
                for who in ("owner", "other")
                for stat in ("attempts", "verified", "usable", "at_gate")
            }
        )
        ok = set()
        for (p, index), (usable, x) in encoded.items():
            if index != slot:
                continue
            for owner, signer in gallery.items():
                who = "owner" if p == owner else "other"
                count[who + "_attempts"] += 1
                count[who + "_usable"] += int(usable)
                if x is None:
                    continue
                count[who + "_at_gate"] += 1
                if recover_probe(signer.reopen(), signer.device, x):
                    count[who + "_verified"] += 1
                    if p == owner:
                        ok.add(p)
        passed &= ok
        readings[name] = dict(count)
    return {
        "readings": readings,
        "both": len(passed),
        "held_out_both": sum(i > LAST_DEV for i in passed),
    }, passed


class Study:
    def __init__(self, people, first):
        self.people = people
        rows = {i: first[i] for i in people if i in first}
        self.model = _fit(rows)
        self.omitted = {i: _fit({j: y for j, y in rows.items() if i != j}) for i in rows}
        ref = {i: y for i, y in rows.items() if i <= LAST_DEV}
        self.individual = {i: _fit({**ref, i: y}) for i, y in rows.items() if i > LAST_DEV}
        sessions = {i: _session(self.model, y) for i, y in rows.items()}
        self.galleries = [
            {i: issue(x, v6.CUTOFF) for i, x in sessions.items()} for _ in range(RUNS)
        ]

    def evaluate(self, second, first_dates, seen):
        probes: Probes = {}
        gaps = []
        for i in self.people:
            date, pair = _read(second[i], seen)
            gap = (date - first_dates[i]).days
            if gap <= 0:
                raise ValueError("Expected a later visit")
            gaps.append(gap)
            for slot, x in enumerate(pair):
                probes[i, slot] = x
        encoded = {k: (row is not None, _encode(self.model, row)) for k, row in probes.items()}
        ids = list(self.galleries[0])
        wrong = sum(
            x is not None and ids[int((self.model.directions @ x).argmax())] != i
            for (i, _), (_, x) in encoded.items()
        )
        if wrong:
            raise ValueError("A wrong participant matched the roster before signing")
        runs = []
        stable = set(self.people)
        for gallery in self.galleries:
            run, ok = _sign(gallery, encoded)
            stable &= ok
            runs.append(run)
        eligible = [i for i in ids if all(probes[i, s] is not None for s in (0, 1))]
        return {
            "people": len(self.people),
            "enrolled": len(ids),
            "eligible": len(eligible),
            "days": [min(gaps), max(gaps)],
            "held_out": sum(i > LAST_DEV for i in self.people),
            "held_out_eligible": sum(i > LAST_DEV for i in eligible),
            "verified_pairs_every_run": sorted(stable),
            "held_out_verified": sum(i > LAST_DEV for i in stable),
            "runs": runs,
            "omitted_screen": _omitted(self.omitted, probes),
            "individual_screen": _single(self.individual, probes),
        }


def report() -> dict[str, Any]:
    model = protocol()
    first_pins = {}
    lab = {}
    field = {}
    for a, b in batched(universe.manifest(), 2):
        i = int(a.person[3:])
        first_pins[i], lab[i] = a, b
    for i, a, b in universe_wild._sources():
        if i in first_pins and first_pins[i].sha256 != a.sha256:
            raise ValueError("Inconsistent enrollment")
        first_pins[i], field[i] = a, b
    dates = {}
    first = {}
    seen = set()
    for i, pin in first_pins.items():
        date, pair = _read(pin, seen)
        dates[i] = date
        if all(x is not None for x in pair):
            first[i] = pair
    studies = {
        "lab": Study(universe.PEOPLE, first),
        "field": Study(universe_wild.PEOPLE, first),
    }
    return {
        "protocol": model,
        "evaluator_sha256": sha256((ROOT / "ml/eval/muse_v6.py").read_bytes()).hexdigest(),
        "lab": studies["lab"].evaluate(lab, dates, seen),
        "field": studies["field"].evaluate(field, dates, seen),
    }


if __name__ == "__main__":
    result = report()
    print(json.dumps(result, indent=2))
    if any(wearable_dates.wrong_person_signed(result[key]) for key in ("lab", "field")):
        raise SystemExit("A wrong-person signature verified")
