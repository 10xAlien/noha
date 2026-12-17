"""Single-enrollment Muse study with public decoys, offline challenge signing only."""

import json
from datetime import date
from functools import cache
from hashlib import sha256
from zipfile import ZipFile

from noha import muse_v7 as model
from noha.encoder import Matrix, normalize

from data import ahn, heroic, muse_single, universe, universe_wild
from ml.eval import muse_v6, wearable_dates
from ml.eval.muse import PEOPLE, ROOT, RUNS
from ml.eval.muse_controls import split
from ml.eval.muse_independent import issue
from ml.eval.recovery import recover_probe

type Slots = tuple[Matrix | None, Matrix | None]
type Visits = dict[tuple[int, int], Slots]
type Models = dict[int, model.PersonalMuse]
LAST_DEV = muse_v6.LAST_DEV
MANIFEST = ROOT / "ml/models/muse-v7.json"


def _describe(data: Matrix) -> Matrix | None:
    if len(data) < model.MIN_CLEAN:
        return None
    row = model.describe(data)
    row.setflags(write=False)
    return row


def _read(pin, seen: set[bytes]) -> tuple[date, Slots]:
    payload = (
        universe_wild._local(pin)
        if isinstance(pin, universe_wild.Pin)
        else universe._local(pin)
    )
    cap = universe._capture(payload, extended=True)
    record = wearable_dates.Recording(pin.person, cap.start, pin.file)
    a, b = wearable_dates._capture([record], lambda _: cap.readings(True), seen)
    return cap.start.date(), (_describe(a), _describe(b))


def _sources():
    for pin in [*universe.manifest(), *universe_wild.manifest()]:
        day = 3 if "Wild" in pin.file else (2 if "Lab2" in pin.file else 1)
        yield int(pin.person[3:]), day, pin


def _panel(visits: Visits, owner: int) -> list[model.Pair]:
    return [
        (a, b)
        for (i, _), (a, b) in sorted(visits.items())
        if i <= LAST_DEV and i != owner and a is not None and b is not None
    ]


@cache
def _development() -> Visits:
    """Cache only pinned public summaries. There is no download path."""
    seen: set[bytes] = set()
    return {(i, day): _read(pin, seen)[1] for i, day, pin in _sources() if i <= LAST_DEV}


def references(owner: int) -> list[model.Pair]:
    """Every visit from the enrolled wearer stays outside the reference bank."""
    if type(owner) is not int or owner not in universe_wild.PEOPLE:
        raise ValueError("Unknown Muse S field enrollment")
    return _panel(_development(), owner)


def _universe() -> tuple[Visits, dict[tuple[int, int], date]]:
    visits: Visits = {}
    dates = {}
    seen: set[bytes] = set()
    for i, day, pin in _sources():
        if (i, day) in visits:
            raise ValueError("Duplicate UNIVERSE visit")
        dates[i, day], visits[i, day] = _read(pin, seen)
    if any(day != 1 and stamp <= dates[i, 1] for (i, day), stamp in dates.items()):
        raise ValueError("Expected dates after Lab 1")
    return visits, dates


def _heroic() -> Visits:
    path = heroic.CACHE / heroic.FILENAME
    if heroic.CACHE.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError("Install the verified HEROIC archive locally")
    visits: Visits = {}
    with path.open("rb") as raw:
        heroic._verify(raw)
        with ZipFile(raw) as archive:
            catalog = heroic._catalog(archive)
            if len(catalog) != len(PEOPLE):
                raise ValueError("Incomplete HEROIC study")
            for i, days in enumerate(catalog, 1):
                for day, meta in enumerate(days, 1):
                    a, b = muse_single.read(archive, meta.path)
                    visits[i, day] = (_describe(a), _describe(b))
    return visits


def _ahn() -> tuple[list[model.Pair], list[Matrix | None]]:
    keys = ahn.catalog()
    ids = sorted({i for i, _ in keys})
    calibration = split(set(ids))
    bank: list[model.Pair] = []
    rest = []
    for i in ids:
        rows = [_describe(ahn.load(p, task)) for p, task in keys if p == i]
        if i in calibration:
            usable = [x for x in rows if x is not None]
            bank.extend(zip(usable[::2], usable[1::2], strict=False))
        rest.extend(rows)
    return bank, rest


def _cosine(matcher, x, freq, cols):
    a, b = matcher.enrollment
    return float(
        normalize((a + b)[0, freq, cols].ravel()) @ normalize(x[0, freq, cols].ravel())
    )


def _decision(matcher, x):
    """Compare three frozen rules. The original screen can never reach key recovery."""
    scores, _, terms = matcher._scores(x)
    fused = scores[-1] + 0.25 * min(terms[18:20].mean(), terms[20:].mean())
    original = bool(
        scores[-1] >= model.MIN_SCORE
        and scores[-1] - scores[:-1].max() >= model.MIN_LEAD
        and fused >= model.MIN_SUPPORT
    )
    accepted = model.accepted(scores, terms)
    if not accepted:
        return original, False, False
    # Additional veto across devices, chosen after seeing the transfer results.
    lag = _cosine(matcher, x, slice(12), slice(34, 40))
    partial = _cosine(matcher, x, slice(2, 12), slice(10, 16))
    joint = lag > 0.33 and (fused > 0.53 or (partial > 0.7 and terms[10:14].mean() > 0.20))
    return original, True, bool(joint)


def _screen(models: Models, probes: Visits):
    """Only test nonowners here. Refuse to sign before all controls finish."""
    total = usable = original = matched = joint = 0
    for owner, matcher in models.items():
        for (p, _), pair in probes.items():
            if p == owner:
                continue
            for row in pair:
                total += 1
                if row is None:
                    continue
                usable += 1
                before, accepted, stricter = _decision(matcher, row)
                original += int(before)
                matched += int(accepted)
                joint += int(stricter)
    return {
        "wrong_attempts": total,
        "wrong_usable": usable,
        "original_matches": original,
        "replay_matches": matched,
        "joint_matches": joint,
    }


def _trial(models: Models, probes: Visits, checks, *, strict: bool):
    people = sorted({p for p, _ in probes})
    owners = [i for i in people if i in models]
    eligible = [
        k for k, pair in probes.items() if k[0] in owners and all(x is not None for x in pair)
    ]
    accepted = {}
    for (p, day), pair in probes.items():
        if p not in models:
            continue
        for slot, row in enumerate(pair):
            if row is None:
                continue
            x = models[p].attempt(row)
            _, replay, joint = _decision(models[p], row)
            if replay != (x is not None):
                raise ValueError("Unexpected screening decision")
            if x is not None and (not strict or joint):
                accepted[p, day, slot] = x
    wrong = checks["joint_matches" if strict else "replay_matches"]
    if wrong:
        raise ValueError("Refusing signatures after wrong-person match")
    runs = []
    stable = set(eligible)
    enrollments = {i: models[i].enroll() for i in owners}
    for _ in range(RUNS):
        credentials = {i: issue(x, model.CUTOFF) for i, x in enrollments.items()}
        verified = set()
        for slot in (0, 1):
            if slot:
                credentials = {i: c.restore() for i, c in credentials.items()}
            for (p, day, index), x in accepted.items():
                if index != slot:
                    continue
                c = credentials[p]
                if recover_probe(c.reopen(), c.device, x):
                    verified.add((p, day, index))
        both = {k for k in eligible if all((*k, s) in verified for s in (0, 1))}
        stable &= both
        runs.append(
            {
                "A": sum(s == 0 for _, _, s in verified),
                "B": sum(s == 1 for _, _, s in verified),
                "both": len(both),
            }
        )
    always = [i for i in owners if all(k in stable for k in probes if k[0] == i)]
    return {
        "people": len(people),
        "enrolled": len(owners),
        "eligible": sum(all(k in eligible for k in probes if k[0] == i) for i in owners),
        "visits": len(probes),
        "eligible_visits": len(eligible),
        "stable_people": len(always),
        "stable_visits": len(stable),
        "verified_pairs_every_run": always,
        "stable_pairs": [list(k) for k in sorted(stable)],
        "owner_readings_at_gate": len(accepted),
        "wrong_usable": checks["wrong_usable"],
        "wrong_attempts": checks["wrong_attempts"],
        "wrong_matches": wrong,
        "wrong_signatures": 0,
        "runs": runs,
    }


def protocol():
    return {
        "scope": "Exploratory offline signatures. Thresholds revised after inspecting UNIVERSE and HEROIC.",
        "last_reference_id": LAST_DEV,
        "minimum_clean_epochs": model.MIN_CLEAN,
        "cutoff": model.CUTOFF,
        "runs": RUNS,
        "sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "services/neuro/noha/muse_v7.py",
                "ml/eval/muse_v7.py",
                "services/neuro/noha/muse_v6.py",
                "services/neuro/noha/muse.py",
                "services/neuro/noha/vault/drift.py",
                "ml/eval/muse_independent.py",
                "ml/eval/wearable_dates.py",
                "data/muse.py",
                "data/universe.py",
                "data/universe.json",
                "data/universe_wild.py",
                "data/universe_wild.json",
                "data/muse_single.py",
                "data/ahn.py",
                "data/heroic.py",
                "ml/eval/muse_controls.py",
                "ml/eval/recovery.py",
                "ml/eval/sealed.py",
            )
        },
    }


def _subset(rows, days):
    return {k: r for k, r in rows.items() if k[1] in days}


def _external(rows):
    return {(p + 1000, d): pair for (p, d), pair in rows.items()}


def _models(rows, day, bank):
    return {
        i: model.PersonalMuse.calibrate((a, b), bank(i))
        for (i, d), (a, b) in rows.items()
        if d == day and a is not None and b is not None
    }


def evaluate(u, h, bank, unknown):
    panel = _panel(u, -1)
    m = _models(u, 1, lambda i: _panel(u, i))
    transfer = _models(h, 2, lambda _: panel)
    mismatched = _models(h, 2, lambda _: bank)
    lab = _subset(u, [2])
    field = _subset(u, [3])
    hero = _subset(h, [4, 5])
    # Never count a reading from the same wearer as a negative in the same dataset.
    # Use a disjoint namespace for external controls.
    outside = {
        (2000 + i, 0): (x, y)
        for i, (x, y) in enumerate(zip(unknown[::2], unknown[1::2], strict=True))
    }
    checks = {
        "lab": _screen({i: m[i] for i, _ in lab if i in m}, lab),
        "field": _screen({i: m[i] for i, _ in field if i in m}, field),
        "universe_other_lab1": _screen(m, _subset(u, [1])),
        "universe_against_heroic": _screen(m, _external(h)),
        "universe_against_ahn": _screen(m, outside),
        "heroic": _screen(transfer, hero),
        "heroic_other_visits": _screen(transfer, _subset(h, [1, 2, 3])),
        "heroic_against_universe": _screen(transfer, _external(u)),
        "heroic_against_ahn": _screen(transfer, outside),
    }
    unsafe_transfer = _screen(mismatched, hero)
    if any(
        row["joint_matches"] or (not k.startswith("heroic") and row["replay_matches"])
        for k, row in checks.items()
    ):
        raise ValueError(f"Wrong-person match, signatures blocked {checks}")
    out = {
        "protocol": protocol(),
        "reference_pairs": len(panel),
        "checks": checks,
        "unused_ahn_panel": unsafe_transfer,
    }
    for name, probes in [("lab", lab), ("field", field)]:
        owners = {p for p, _ in probes if p > LAST_DEV}
        result = _trial(m, probes, checks[name], strict=False)
        result["outside_panel_people"] = len(owners)
        result["outside_panel_verified"] = len(
            owners.intersection(result["verified_pairs_every_run"])
        )
        out[name] = result
    out["joint"] = {
        "lab": _trial(m, lab, checks["lab"], strict=True),
        "field": _trial(m, field, checks["field"], strict=True),
    }
    out["heroic"] = _trial(transfer, hero, checks["heroic"], strict=True)
    return out


def report():
    if json.loads(MANIFEST.read_bytes()) != protocol():
        raise ValueError("Restore the pinned Muse v7 protocol")
    u, _ = _universe()
    return evaluate(u, _heroic(), *_ahn())


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
