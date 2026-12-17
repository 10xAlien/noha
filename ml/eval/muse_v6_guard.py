"""Rerun v6 with the post-study spectral veto, absent wearers and Muse 2 controls."""

import json
from hashlib import sha256
from itertools import batched
from pathlib import Path

from noha import muse_v6_guard as guard

from data import ahn, universe, universe_wild
from ml.eval import muse_v6 as study
from ml.eval import muse_v6_personal as personal
from ml.eval import wearable_dates
from ml.eval.muse import ROOT, RUNS
from ml.eval.muse_independent import issue


def _external(models, controls):
    result = {}
    for name, readings in controls.items():
        result[name] = {
            "readings": len(readings),
            "usable": sum(x is not None for x in readings),
            **{
                k: sum(study._encode(model, row) is not None for row in readings)
                for k, model in models.items()
            },
        }
    return result


class Study:
    def __init__(self, people, first):
        self.people = people
        rows = {i: first[i] for i in people if i in first}
        self.ids = list(rows)
        self.original = study._fit(rows)
        self.model = guard.OneDayMuse.calibrate(list(rows.values()))
        self.omitted = {
            i: guard.OneDayMuse.calibrate([y for j, y in rows.items() if j != i]) for i in rows
        }
        sessions = {i: study._session(self.model, y) for i, y in rows.items()}
        self.galleries = [
            {i: issue(x, guard.CUTOFF) for i, x in sessions.items()} for _ in range(RUNS)
        ]

    def evaluate(self, second, first_dates, seen, controls):
        probes = {}
        for i in self.people:
            date, pair = study._read(second[i], seen)
            if date <= first_dates[i]:
                raise ValueError("Expected a later date")
            for slot, x in enumerate(pair):
                probes[i, slot] = x
        checks = _external({"original": self.original, "guarded": self.model}, controls)
        absent = study._omitted(self.omitted, probes)
        encoded = {
            k: (row is not None, study._encode(self.model, row)) for k, row in probes.items()
        }
        wrong = sum(
            x is not None and self.ids[int((self.model.directions @ x).argmax())] != i
            for (i, _), (_, x) in encoded.items()
        )
        if wrong or absent["matches"] or any(x["guarded"] for x in checks.values()):
            raise ValueError(f"Wrong match before signing: {wrong}, {absent}, {checks}")
        runs = []
        stable = set(self.ids)
        for gallery in self.galleries:
            run, ok = study._sign(gallery, encoded)
            stable &= ok
            runs.append(run)
        return {
            "people": len(self.people),
            "enrolled": len(self.ids),
            "verified_pairs_every_run": sorted(stable),
            "external_screen": checks,
            "omitted_screen": absent,
            "runs": runs,
        }


def report():
    study.protocol()
    first_pins = {}
    lab = {}
    wild = {}
    for a, b in batched(universe.manifest(), 2):
        i = int(a.person[3:])
        first_pins[i], lab[i] = a, b
    for i, a, b in universe_wild._sources():
        first_pins[i], wild[i] = a, b
    seen = set()
    visits = {i: study._read(pin, seen) for i, pin in first_pins.items()}
    first = {i: pair for i, (_, pair) in visits.items() if all(x is not None for x in pair)}
    dates = {i: date for i, (date, _) in visits.items()}
    studies = {
        "lab": Study(universe.PEOPLE, first),
        "field": Study(universe_wild.PEOPLE, first),
    }
    panel, extra = personal._heroic()
    controls = {
        "heroic": [x for pair in panel for x in pair] + personal._controls(extra),
        "ahn": personal._controls([ahn.load(*k) for k in ahn.catalog()]),
    }
    return {
        "scope": "Post-study rejection check. All groups have already been inspected.",
        "sha256": {
            str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest()
            for p in (
                Path(__file__),
                Path(guard.__file__),
                Path(study.__file__),
                Path(personal.__file__),
                study.MANIFEST,
            )
        },
        "lab": studies["lab"].evaluate(lab, dates, seen, controls),
        "field": studies["field"].evaluate(wild, dates, seen, controls),
    }


if __name__ == "__main__":
    result = report()
    print(json.dumps(result, indent=2))
    if any(wearable_dates.wrong_person_signed(result[key]) for key in ("lab", "field")):
        raise SystemExit("Wrong-person signature")
