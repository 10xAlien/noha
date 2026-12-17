"""Offline one-wearer Muse comparisons and signing. Add --heroic for the Muse 2 cohort."""

import argparse
import itertools
import json
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from enum import IntEnum
from hashlib import sha256
from typing import Any
from zipfile import ZipFile

import numpy as np
from noha import muse_portable as model
from noha.encoder import Matrix

from data import heroic, muse, muse_single, universe, universe_wild
from ml.eval.muse import PEOPLE, RETURNS, ROOT, RUNS
from ml.eval.muse_independent import issue
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local
from ml.eval.wearable_dates import _totals

CUTOFF = 1.95
type Pair = tuple[Matrix | None, Matrix | None]
type Key = tuple[int, int]  # participant, return visit
type Captures = Iterator[tuple[int, int, universe.Capture, universe.Capture]]


@dataclass(repr=False)
class Study:
    enrollment: dict[int, Pair]
    returns: dict[Key, Pair]
    gaps: dict[Key, int]
    restore_before: tuple[int, int]  # visit, slot (0 = A, 1 = B)


def _describe(epochs: Matrix, seen: set[bytes]) -> Matrix | None:
    if epochs.ndim != 3 or epochs.shape[1:] != (4, muse.SAMPLES) or epochs.dtype.kind != "f":
        raise ValueError("Expected clean epochs of four native Muse channels")
    if len(epochs) and not muse.quality(epochs).all():
        raise ValueError("Invalid pre-screened Muse epoch")
    for epoch in epochs:
        digest = sha256(epoch.astype("<f4").tobytes()).digest()
        if digest in seen:
            raise ValueError("Repeated clean epoch")
        seen.add(digest)
    if len(epochs) < model.MIN_CLEAN:
        return None
    result = model.transform(epochs)
    if result.shape != (model.WIDTH,) or not np.isfinite(result).all():
        raise ValueError("Invalid Muse descriptor")
    return result


def _halves(capture: universe.Capture, seen: set[bytes]) -> Pair:
    usable = capture._usable()
    raw = capture.volts[:, : len(usable) * muse.SAMPLES].reshape(4, len(usable), muse.SAMPLES)
    clean = raw.transpose(1, 0, 2)[usable]
    middle = len(clean) // 2
    return _describe(clean[:middle], seen), _describe(clean[middle:], seen)


def _labs() -> Captures:
    for first, second in itertools.batched(universe.manifest(), 2):
        lab1, lab2 = universe.load(first, extended=True), universe.load(second, extended=True)
        gap = (lab2.start.date() - lab1.start.date()).days
        if first.person != second.person or gap <= 0:
            raise ValueError("Expected distinct chronological lab dates for one participant")
        yield int(first.person[3:]), gap, lab1, lab2


def _universe(captures: Captures, people: tuple[int, ...]) -> Study:
    seen: set[bytes] = set()
    study = Study({}, {}, {}, (2, 1))
    for person, (i, gap, lab, later) in zip(people, captures, strict=True):
        if i != person or gap <= 0 or (later.start.date() - lab.start.date()).days != gap:
            raise ValueError("Unexpected UNIVERSE roster or chronology")
        study.enrollment[i] = _halves(lab, seen)
        study.returns[i, 2] = _halves(later, seen)
        study.gaps[i, 2] = gap
    return study


def _heroic() -> Study:
    # Open the verified local archive directly. The standard HEROIC loader fetches on miss.
    path = heroic.CACHE / heroic.FILENAME
    if heroic.CACHE.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a local HEROIC archive")
    seen: set[bytes] = set()
    study = Study({}, {}, {}, (5, 0))
    with path.open("rb") as stream:
        heroic._verify(stream)
        with ZipFile(stream) as archive:

            def read(name: str) -> Pair:
                a, b = muse_single.read(archive, name)
                return _describe(a, seen), _describe(b, seen)

            for person, visits in zip(PEOPLE, heroic._catalog(archive), strict=True):
                first = visits[1]
                study.enrollment[person] = read(first.path)
                for day in RETURNS:
                    if len(visits) >= day:
                        later = visits[day - 1]
                        study.gaps[person, day] = (later.start.date() - first.start.date()).days
                        study.returns[person, day] = read(later.path)
    if Counter(day for _, day in study.returns) != {4: 12, 5: 8}:
        raise ValueError("Unexpected HEROIC return roster")
    return study


class Result(IntEnum):
    SHORT = 0
    NO_MATCH = 1
    NO_SIGNATURE = 2
    VERIFIED = 3


type Trials = dict[tuple[int, int, int], tuple[Result, Result]]  # owner, claimant, day


def _challenge(row: Local, a: Matrix, b: Matrix, probe: Matrix | None) -> Result:
    if probe is None:
        return Result.SHORT
    decision = np.asarray(model.matches(a, b, probe))
    if decision.shape != () or decision.dtype.kind != "b":
        raise ValueError("Expected one boolean Muse decision")
    if not decision:
        return Result.NO_MATCH
    if not recover_probe(row.reopen(), row.device, model.embedding(probe)):
        return Result.NO_SIGNATURE
    return Result.VERIFIED


def _run(study: Study) -> Trials:
    # One enrollment at a time. No other person's signal enters this credential or match.
    trials: Trials = {}
    for owner, (a, b) in study.enrollment.items():
        if a is None or b is None:
            continue
        row = issue(np.stack([model.embedding(a), model.embedding(b)]), CUTOFF)
        for day in sorted({d for _, d in study.returns}):
            readings = {i: pair for (i, d), pair in study.returns.items() if d == day}
            first = {}
            for slot in (0, 1):
                if (day, slot) == study.restore_before:
                    row = row.restore()
                # Challenge B even when A failed, including probes from unenrolled people.
                for person, pair in readings.items():
                    value = _challenge(row, a, b, pair[slot])
                    if slot == 0:
                        first[person] = value
                    else:
                        trials[owner, person, day] = first[person], value
    return trials


def _counts(pairs: list[tuple[Result, Result]], opportunities: int) -> dict[str, int]:
    counts = Counter(itertools.chain.from_iterable(pairs))
    usable = counts.total() - counts[Result.SHORT]
    matched = counts[Result.NO_SIGNATURE] + counts[Result.VERIFIED]
    return {
        "cohort_readings": 2 * opportunities,
        "against_enrolled": counts.total(),
        "usable_comparisons": usable,
        "raw_matches": matched,
        "verified": counts[Result.VERIFIED],
        "rejected": 2 * opportunities - counts[Result.VERIFIED],
        "unavailable_enrollment": 2 * opportunities - counts.total(),
        "short_probes": counts[Result.SHORT],
        "rejected_by_match": counts[Result.NO_MATCH],
        "rejected_by_gate": counts[Result.NO_SIGNATURE],
        "both_raw_matches": sum(min(pair) >= Result.NO_SIGNATURE for pair in pairs),
        "both_verified": sum(min(pair) == Result.VERIFIED for pair in pairs),
    }


def _summary(study: Study, people: set[int], runs: list[Trials]) -> dict[str, Any]:
    roster = {key for key in study.returns if key[0] in people}
    enrolled = {i for i in people if all(x is not None for x in study.enrollment[i])}
    eligible = {
        key
        for key in roster
        if key[0] in enrolled and all(x is not None for x in study.returns[key])
    }
    stable = roster.copy()
    reports = []
    for trials in runs:
        own = {}
        wrong = []
        for owner in enrolled:
            for i, day in roster:
                pair = trials[owner, i, day]
                if owner == i:
                    own[i, day] = pair
                else:
                    wrong.append(pair)
        passed = {key for key, pair in own.items() if min(pair) == Result.VERIFIED}
        stable &= passed
        reports.append(
            {
                "enrolled": len(enrolled),
                "eligible_return_days": len(eligible),
                "owner": _counts(list(own.values()), len(roster)),
                "other": _counts(wrong, (len(people) - 1) * len(roster)),
                "owner_pairs_rejected": len(roster) - len(passed),
                **_totals(passed, roster),
            }
        )
    gaps = Counter(study.gaps[key] for key in roster)
    return {
        "people": len(people),
        "enrolled": len(enrolled),
        "return_days": len(roster),
        "people_with_multiple_returns": sum(
            n > 1 for n in Counter(i for i, _ in roster).values()
        ),
        "eligible_return_days": len(eligible),
        "calendar_day_gaps": dict(sorted(gaps.items())),
        "runs": reports,
        "same_returns_every_run": _totals(stable, roster),
    }


def evaluate(study: Study, *, held_out: bool = False) -> dict[str, Any]:
    people = set(study.enrollment)
    if (
        len(people) < 2
        or {i for i, _ in study.returns} != people
        or study.returns.keys() != study.gaps.keys()
        or any(gap <= 0 for gap in study.gaps.values())
        or study.restore_before[0] not in {d for _, d in study.returns}
        or study.restore_before[1] not in (0, 1)
    ):
        raise ValueError("Incomplete cross-day roster")
    runs = [_run(study) for _ in range(RUNS)]
    result = _summary(study, people, runs)
    if held_out:
        # Restrict both owners and claimants, reusing the exact all-cohort decisions.
        result["held_out"] = _summary(study, {i for i in people if i >= 113}, runs)
    return result


def protocol(include_heroic: bool) -> dict[str, Any]:
    files = (
        "data/universe.json",
        "data/universe.py",
        "data/universe_wild.json",
        "data/universe_wild.py",
        "data/heroic.py",
        "data/muse.py",
        "data/muse_single.py",
        "data/muse_capture.py",
        "ml/eval/muse.py",
        "ml/eval/muse_independent.py",
        "ml/eval/muse_portable.py",
        "ml/eval/recovery.py",
        "ml/eval/sealed.py",
        "ml/eval/wearable_dates.py",
        "services/neuro/noha/encoder.py",
        "services/neuro/noha/muse.py",
        "services/neuro/noha/muse_portable.py",
        "services/neuro/noha/vault/drift.py",
        "services/neuro/noha/vault/gate.py",
        "services/neuro/noha/vault/projection.py",
        "services/neuro/noha/vault/signing.py",
    )
    return {
        "profile": model.__name__,
        "runs": RUNS,
        "sealed_cutoff": CUTOFF,
        "minimum_clean_epochs": model.MIN_CLEAN,
        "universe": "Lab1 enrollment. Extended prefixes split at the median clean epoch. Restore before B.",
        "split": "Lab 101–111 used for calibration. Wild returns are new. Held out restricts both owners and claimants to 113–124, excluding 120.",
        "denominators": "Cohort readings include failed enrollments and short probes. Usable comparisons require enrollment and a full probe. A return passes only when A and B both verify.",
        "heroic": {
            "archive_sha256": heroic.SHA256,
            "enroll": 2,
            "returns": list(RETURNS),
            "restore_before": 5,
        }
        if include_heroic
        else None,
        "sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files},
    }


def report(*, include_heroic: bool = False) -> dict[str, Any]:
    spec = protocol(include_heroic)
    sites = {
        "universe_lab": evaluate(_universe(_labs(), universe.PEOPLE), held_out=True),
        "universe_wild": evaluate(
            _universe(universe_wild.pairs(), universe_wild.PEOPLE), held_out=True
        ),
    }
    if include_heroic:
        sites["heroic"] = evaluate(_heroic())
    if protocol(include_heroic) != spec:
        raise ValueError("Evaluation inputs changed during the study")
    return {
        "scope": "Offline EEG matching and verified signatures on random digests. The two UNIVERSE cohorts share Lab1 recordings.",
        "protocol": spec,
        "sites": sites,
    }


def wrong_match(result: dict[str, Any]) -> bool:
    return any(
        run["other"]["raw_matches"] or run["other"]["verified"]
        for site in result["sites"].values()
        for run in site["runs"]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--heroic", action="store_true", help="Include HEROIC visits 4 and 5")
    result = report(include_heroic=parser.parse_args().heroic)
    print(json.dumps(result, indent=2, allow_nan=False))
    if wrong_match(result):
        raise SystemExit("A wrong-person match or signature occurred.")
