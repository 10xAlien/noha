"""Exploratory one-at-a-time enrollment with two fixed reference panels. Offline only."""

import json
from dataclasses import dataclass
from hashlib import sha256
from itertools import batched
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from noha import muse_v6 as encoder
from noha.encoder import Matrix, normalize

from data import ahn, heroic, muse_single, universe, universe_wild
from ml.eval import muse_v6 as study
from ml.eval.muse import PEOPLE, RUNS
from ml.eval.muse_independent import issue
from ml.eval.recovery import recover_probe

type Panel = list[study.Pair]
type Models = tuple[encoder.OneDayMuse, encoder.OneDayMuse]


@dataclass(frozen=True)
class Evidence:
    joint: float
    lead: float
    spectral: float
    spectral_lead: float
    support: float
    lag: float
    repeat: float

    def allows_phase(self):
        return (
            self.joint >= 1.19
            and self.lead >= 0.07
            and self.spectral >= 0.20
            and self.spectral_lead >= 0.025
            and self.support >= 1.045
            and self.lag >= max(0.40, self.repeat - 0.18)
        )

    def allows_spectrum(self):
        return (
            self.joint >= 1.15
            and self.lead >= 0.07
            and self.spectral >= 0.30
            and self.spectral_lead >= 0.15
            and self.support >= 0.98
            and self.lag >= 0.30
        )


def evidence(model: encoder.OneDayMuse, row: encoder.Reading):
    x = encoder._contacts((row.contact - model.center.contact) / model.scale.contact)
    z = encoder._spectra(
        (row.spectrum - model.center.spectrum) / model.scale.spectrum, model.weights
    )
    support = encoder._pair(model.first, model.second, row.contact)
    spectral = z @ model.spectrum_map
    joint = support + 0.30 * (x @ model.contact_map) + 0.25 * spectral
    # The final row is the single enrollment. Public references only act as competitors.
    a, b = model.first[-1, 72:144], model.second[-1, 72:144]
    lag = normalize(a + b) @ normalize(row.contact[72:144])
    repeat = normalize(a) @ normalize(b)
    return Evidence(
        joint[-1],
        joint[-1] - joint[:-1].max(),
        spectral[-1],
        spectral[-1] - spectral[:-1].max(),
        support[-1],
        lag,
        repeat,
    )


def passes(a: Evidence, b: Evidence) -> bool:
    return (a.allows_phase() and b.allows_phase()) or (
        a.allows_spectrum() and b.allows_spectrum()
    )


def vector(models: Models, row: encoder.Reading) -> Matrix:
    # Both continuous projections retain the current waveform's residual.
    return normalize(np.concatenate([m.encode(row, enrollment=True) for m in models]))


def attempt(models: Models, row: encoder.Reading | None) -> Matrix | None:
    if row is None or not passes(evidence(models[0], row), evidence(models[1], row)):
        return None
    return vector(models, row)


def _heroic():
    path = heroic.CACHE / heroic.FILENAME
    if path.is_symlink() or not path.is_file():
        raise ValueError("Install the local HEROIC cache")
    panel = []
    controls = []
    with path.open("rb") as raw:
        heroic._verify(raw)
        with ZipFile(raw) as archive:
            visits = heroic._catalog(archive)
            if len(visits) != len(PEOPLE):
                raise ValueError("Incomplete HEROIC group")
            for days in visits:
                for day, meta in enumerate(days, 1):
                    a, b = muse_single.read(archive, meta.path)
                    if day == 2:
                        panel.append((encoder.describe(a), encoder.describe(b)))
                    else:
                        controls.extend((a, b))
    return panel, controls


def _controls(recordings):
    return [encoder.describe(v) if len(v) >= encoder.MIN_CLEAN else None for v in recordings]


def _screen(models, controls):
    matches = 0
    for model in models.values():
        for row in controls:
            matches += int(attempt(model, row) is not None)
    return {
        "recordings": len(controls),
        "usable_comparisons": sum(x is not None for x in controls) * len(models),
        "wrong_matches": matches,
    }


def _study(people, probes, models, enrollments):
    owners = [p for p in people if p in models]
    tests = {
        (owner, p, s): attempt(models[owner], probes[p, s])
        for owner in owners
        for p in people
        for s in (0, 1)
    }
    wrong = [k for k in tests if k[0] != k[1] and probes[k[1], k[2]] is not None]
    if any(tests[k] is not None for k in wrong):
        raise ValueError("Wrong-person match in pre-signing screen")
    runs = []
    stable = set(owners)
    for _ in range(RUNS):
        both = set(owners)
        counts = []
        gallery = {owner: issue(enrollments[owner], encoder.CUTOFF) for owner in owners}
        for slot in (0, 1):
            if slot:
                gallery = {i: row.restore() for i, row in gallery.items()}
            passed = set()
            for (owner, p, s), x in tests.items():
                if s != slot or x is None:
                    continue
                item = gallery[owner]
                if recover_probe(item.reopen(), item.device, x):
                    if owner != p:
                        raise ValueError("Wrong-person signature")
                    passed.add(owner)
            counts.append(len(passed))
            both &= passed
        stable &= both
        runs.append({"A": counts[0], "B": counts[1], "both": len(both), "other_verified": 0})
    return {
        "people": sum(p > study.LAST_DEV for p in people),
        "enrolled": len(owners),
        "eligible": sum(all(probes[i, s] is not None for s in (0, 1)) for i in owners),
        "wrong_comparisons": len(wrong),
        "wrong_matches": 0,
        "verified_pairs_every_run": sorted(stable),
        "runs": runs,
    }


def report():
    study.protocol()
    hero, external = _heroic()
    first = {}
    lab = {}
    field = {}
    for a, b in batched(universe.manifest(), 2):
        i = int(a.person[3:])
        first[i], lab[i] = a, b
    for i, a, b in universe_wild._sources():
        first[i], field[i] = a, b
    seen = set()
    visits = {i: study._read(pin, seen) for i, pin in first.items()}
    eligible = {i: x for i, (_, x) in visits.items() if all(r is not None for r in x)}
    panel = [pair for i, pair in eligible.items() if i <= study.LAST_DEV]
    if len(panel) != 9 or len(hero) != 12:
        raise ValueError("Incomplete fixed references")
    models = {}
    enrollments = {}
    for i, pair in eligible.items():
        if i <= study.LAST_DEV:
            continue
        models[i] = (
            encoder.OneDayMuse.calibrate([*panel, pair]),
            encoder.OneDayMuse.calibrate([*hero, pair]),
        )
        enrollments[i] = np.stack([vector(models[i], row) for row in pair])
    controls = {
        "heroic_other_visits": _screen(models, _controls(external)),
        "ahn": _screen(models, _controls([ahn.load(*k) for k in ahn.catalog()])),
    }
    if any(row["wrong_matches"] for row in controls.values()):
        raise ValueError("External control matched before signing")
    result = {
        "scope": "Exploratory after first v6 results. One enrollment at a time with fixed public references.",
        "sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "references": {"UNIVERSE_Lab1": len(panel), "HEROIC_Visit2": len(hero)},
        "controls": controls,
    }
    for key, pins in [("lab", lab), ("field", field)]:
        probes = {}
        for i, pin in pins.items():
            date, pair = study._read(pin, seen)
            if date <= visits[i][0]:
                raise ValueError("Return must follow enrollment")
            for slot, row in enumerate(pair):
                probes[i, slot] = row
        result[key] = _study(list(pins), probes, models, enrollments)
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
