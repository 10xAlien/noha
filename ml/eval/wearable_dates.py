"""Offline signature challenges for independent, repeated four-channel headband recordings."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from hashlib import file_digest, sha256
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
from noha import muse_v4_1
from noha.encoder import Matrix
from scipy.signal import resample_poly

from data import muse
from ml.eval.muse import RUNS, probe
from ml.eval.muse_independent import issue
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local


@dataclass(frozen=True, slots=True, repr=False)
class Recording:
    person: str
    start: datetime
    source: str
    rate: int = 256


type Loader = Callable[[Recording], Matrix]
type Visit = list[Recording]
type Gallery = dict[int, Local]
type Returns = set[tuple[int, int]]


def _cohort(records: Iterable[Recording]) -> list[list[Visit]]:
    days: dict[str, dict[date, Visit]] = defaultdict(lambda: defaultdict(list))
    people: dict[str, str] = {}
    offsets: dict[str, timedelta | None] = {}
    sources = set()
    for row in records:
        if (
            not isinstance(row.start, datetime)
            or type(row.rate) is not int
            or not 80 <= row.rate <= 4096
            or not isinstance(row.person, str)
            or not re.fullmatch(r"[A-Za-z0-9_.-]+", row.person)
            or not isinstance(row.source, str)
            or not row.source.strip()
            or row.source != row.source.strip()
        ):
            raise ValueError("Invalid person, time, source or sample rate")
        if people.setdefault(row.person.casefold(), row.person) != row.person:
            raise ValueError("Ambiguous person identifiers")
        offset = row.start.utcoffset()
        if offsets.setdefault(row.person, offset) != offset:
            raise ValueError("Use a consistent time zone per person")
        if row.source in sources:
            raise ValueError("Repeated recording source")
        sources.add(row.source)
        day = days[row.person][row.start.date()]
        day.append(row)
        if len(day) > 2:
            raise ValueError("Supply one or two recordings per date")
    if len(days) < 3 or any(len(values) < 2 for values in days.values()):
        raise ValueError("Need three or more people, each with at least two distinct dates")
    return [
        [sorted(files, key=lambda r: r.start) for _, files in sorted(dates.items())]
        for dates in days.values()
    ]


def _clean(x: Matrix, rate: int) -> Matrix:
    # Filter the two readings separately, including when they share a source file.
    width = rate * 4
    count = x.shape[1] // width
    if not count:
        return np.empty((0, 4, muse.SAMPLES))
    full = x[:, : count * width]
    if rate != muse.HZ:
        full = resample_poly(full, muse.HZ, rate, axis=1, padtype="line")
    epochs = full.reshape(4, count, muse.SAMPLES).transpose(1, 0, 2)
    return epochs[muse.quality(epochs).all(axis=1)]


def _capture(visit: Visit, load: Loader, seen: set[bytes]) -> tuple[Matrix, Matrix]:
    samples = []
    end = None
    for row in visit:
        if end is not None and row.start < end:
            raise ValueError("Overlapping recordings")
        raw = np.asarray(load(row))
        if (
            raw.ndim != 2
            or raw.shape[0] != 4
            or raw.shape[1] == 0
            or raw.dtype.kind != "f"
            or not np.isfinite(raw).all()
        ):
            raise ValueError("Expected four channels of finite floating-point volts")
        end = row.start + timedelta(seconds=raw.shape[1] / row.rate)
        if (end - timedelta(microseconds=1)).date() != row.start.date():
            raise ValueError("A recording crosses a calendar day")
        digest = sha256(raw.astype("<f4", copy=False).tobytes()).digest()
        if digest in seen:
            raise ValueError("Duplicate source signal")
        seen.add(digest)
        x = raw.astype(np.float64, copy=False)
        if len(visit) == 1:
            midpoint = (x.shape[1] // (8 * row.rate)) * 4 * row.rate
            samples.extend(
                (_clean(x[:, :midpoint], row.rate), _clean(x[:, midpoint:], row.rate))
            )
        else:
            samples.append(_clean(x, row.rate))
    for reading in samples:
        for epoch in reading:
            # Catch excerpts copied between slots or people even if the files differ.
            digest = sha256(b"epoch" + epoch.astype("<f4").tobytes()).digest()
            if digest in seen:
                raise ValueError("Repeated clean epoch")
            seen.add(digest)
    return samples[0], samples[1]


def _verify(
    gallery: Gallery, probes: dict[tuple[int, int], list[Matrix | None]]
) -> tuple[dict[str, Any], Returns]:
    passed = set(probes)
    readings = {}
    for index, slot in enumerate(("A", "B")):
        if index:
            gallery = {i: row.restore() for i, row in gallery.items()}
        counts = {
            f"{kind}_{item}": 0
            for kind in ("owner", "other")
            for item in ("attempts", "verified", "rejected_before_gate")
        }
        successes = set()
        for key, pair in probes.items():
            sample = pair[index]
            for owner, row in gallery.items():
                same = owner == key[0]
                kind = "owner" if same else "other"
                counts[f"{kind}_attempts"] += 1
                if sample is None:
                    counts[f"{kind}_rejected_before_gate"] += 1
                elif recover_probe(row.reopen(), row.device, sample):
                    counts[f"{kind}_verified"] += 1
                    if same:
                        successes.add(key)
        passed &= successes
        readings[slot] = counts
    return readings, passed


def _totals(passed: Returns, roster: Returns) -> dict[str, int]:
    available = Counter(i for i, _ in roster)
    hits = Counter(i for i, _ in passed)
    return {
        "both_on_return_days": len(passed),
        "people_at_least_once": len(hits),
        "people_every_available_day": sum(hits[i] == n for i, n in available.items()),
        "people_both_days": sum(n >= 2 for n in hits.values()),
    }


def evaluate(
    records: Iterable[Recording], load: Loader, profile: ModuleType = muse_v4_1
) -> dict[str, Any]:
    """Fit each person's first date only. Every later date faces every issued credential."""
    cohort = _cohort(records)
    seen: set[bytes] = set()
    enrollment = {}
    for i, days in enumerate(cohort):
        pair = _capture(days[0], load, seen)
        if min(map(len, pair)) >= profile.MIN_CLEAN:
            enrollment[i] = pair
    if len(enrollment) < 3:
        raise ValueError("Fewer than three people supplied enough clean enrollment EEG")
    model = profile.OneDayMuse.fit(list(enrollment.values()))
    sessions = {i: model.enroll(pair) for i, pair in enrollment.items()}
    galleries = [
        {i: issue(x, profile.CUTOFF) for i, x in sessions.items()} for _ in range(RUNS)
    ]
    # Delay *all* return signal access until the fit and every enrollment are complete.
    probes = {
        (i, visit): [probe(model, x) for x in _capture(day, load, seen)]
        for i, days in enumerate(cohort)
        for visit, day in enumerate(days[1:], 1)
    }
    roster = set(probes)
    stable = roster.copy()
    runs = []
    for gallery in galleries:
        readings, passed = _verify(gallery, probes)
        stable &= passed
        runs.append({"readings": readings, **_totals(passed, roster)})
    return {
        "scope": "Local signature challenges with one enrollment date and later recordings.",
        "protocol": {
            "profile": profile.__name__,
            "sealed_cutoff": profile.CUTOFF,
            "minimum_clean_epochs": profile.MIN_CLEAN,
            "runs": RUNS,
            "restore_before": "B",
            "model_sha256": sha256(Path(profile.__file__).read_bytes()).hexdigest(),
            "evaluator_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        "people": len(cohort),
        "enrolled": len(enrollment),
        "return_days": len(roster),
        "people_with_multiple_returns": sum(len(days) > 2 for days in cohort),
        "runs": runs,
        "same_returns_every_run": _totals(stable, roster),
    }


def wrong_person_signed(result: dict[str, Any]) -> bool:
    return any(
        reading["other_verified"]
        for run in result["runs"]
        for reading in run["readings"].values()
    )


def from_manifest(path: Path, profile: ModuleType = muse_v4_1) -> dict[str, Any]:
    """Only accept pinned local NumPy files directly beside a private CSV manifest."""
    records = []
    digests: dict[str, str] = {}
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a local CSV manifest")
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != ["person", "start", "source", "rate", "sha256"]:
            raise ValueError("Invalid manifest header")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError("Incomplete manifest row")
            name = row["source"]
            digest = row["sha256"]
            if (
                not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*\.npy", name)
                or not re.fullmatch(r"[a-f0-9]{64}", digest)
                or "T" not in row["start"]
            ):
                raise ValueError("Invalid recording name, digest or start time")
            digests[name] = digest
            start = datetime.fromisoformat(row["start"])
            records.append(Recording(row["person"], start, name, int(row["rate"])))

    def load(row: Recording) -> Matrix:
        source = path.parent / row.source
        if source.is_symlink() or not source.is_file():
            raise ValueError("Expected a regular local NumPy file")
        with source.open("rb") as raw:
            if file_digest(raw, "sha256").hexdigest() != digests[row.source]:
                raise ValueError("Recording checksum mismatch")
            raw.seek(0)
            return np.lib.format.read_array(raw, allow_pickle=False)

    return evaluate(records, load, profile)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        result = from_manifest(args.manifest)
    except (ValueError, OSError, EOFError, csv.Error):
        raise SystemExit(
            "Check the recording manifest, dates, signals and enrollment quality."
        ) from None
    print(json.dumps(result, indent=2))
    if wrong_person_signed(result):
        raise SystemExit("A wrong-person signature verified.")
