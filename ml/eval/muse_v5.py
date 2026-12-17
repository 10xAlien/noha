"""Reproduce the public-cohort replay and every contiguous-window v5 control offline."""

import argparse
import json
from dataclasses import asdict, dataclass
from hashlib import sha256

import numpy as np
from noha import muse_portable as pair
from noha.encoder import Matrix, normalize
from noha.muse_v5 import CUTOFF, MIN_CLEAN, OneDayMuse

from data import ahn
from ml.eval import muse_v4_2 as baseline
from ml.eval import muse_v4_stress as stress
from ml.eval.muse import PEOPLE, RETURNS, ROOT, RUNS, totals, verify
from ml.eval.muse_independent import issue
from ml.eval.muse_v4 import Comparisons, windows, wrong_person_signed
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

MANIFEST = baseline.MANIFEST.with_name("muse-v5.json")


def protocol() -> dict[str, object]:
    return {
        **baseline.protocol(),
        "sealed_cutoff": CUTOFF,
        "sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "ml/models/muse-v4.2.json",
                "services/neuro/noha/muse_portable.py",
                "services/neuro/noha/muse_v5.py",
                "ml/eval/muse_v5.py",
                "ml/eval/muse_independent.py",
            )
        },
    }


def check() -> None:
    baseline.check()
    if json.loads(MANIFEST.read_bytes()) != protocol() or MIN_CLEAN != stress.MIN_CLEAN:
        raise ValueError("Restore the pinned Muse v5 protocol")


@dataclass
class Gallery:
    model: OneDayMuse
    sessions: dict[int, Matrix]

    @classmethod
    def fit(cls, readings: baseline.Captures) -> "Gallery":
        model = OneDayMuse.fit(list(readings.values()))
        return cls(model, {i: model.enroll(x) for i, x in readings.items()})

    def credentials(self) -> list[dict[int, Local]]:
        return [{p: issue(x, CUTOFF) for p, x in self.sessions.items()} for _ in range(RUNS)]

    def probe(self, data: Matrix) -> Matrix | None:
        if len(data) < MIN_CLEAN:
            return None
        try:
            return self.model.probe(data)
        except ValueError as exc:
            if str(exc) != "Outside Muse signal support":
                raise
            return None


def report() -> dict[str, object]:
    check()
    enrollment, readings = baseline._recordings(RETURNS)
    primary = Gallery.fit(enrollment)
    galleries = primary.credentials()
    full = {d: {} for d in RETURNS}
    for (d, person), data in readings.items():
        full[d][person] = [primary.probe(x) for x in data]
    roster = set(readings)
    stable = roster.copy()
    runs = []
    for gallery in galleries:
        visits, passed = verify(gallery, full)
        stable &= passed
        runs.append({"visits": visits, **totals(passed, roster)})

    controls: dict[str, dict[str, Comparisons]] = {}

    def record(
        group: str,
        owner: int | None,
        kind: str,
        sample: Matrix | None,
        keys: list[dict[int, Local]],
        size: int = len(PEOPLE),
    ) -> None:
        counts = controls.setdefault(group, {}).setdefault(kind, Comparisons())
        counts.add(owner, sample, keys, size)

    for (_, p), data in readings.items():
        for x in data:
            for label, part in windows(x):
                if label != "full":
                    record("enrolled", p, label, primary.probe(part), galleries)
    for key, dev in baseline._external().items():
        group = "external_development" if dev else "external_confirmation"
        for label, part in windows(ahn.load(*key)):
            record(group, None, label, primary.probe(part), galleries)
    for excluded in PEOPLE:
        reduced = Gallery.fit({i: x for i, x in enrollment.items() if i != excluded})
        tests = [
            (label, reduced.probe(part))
            for (_, person), readings_ab in readings.items()
            if person == excluded
            for x in readings_ab
            for label, part in windows(x)
        ]
        keys = reduced.credentials() if any(x is not None for _, x in tests) else []
        for label, sample in tests:
            record("omitted", None, label, sample, keys, len(reduced.sessions))

    return {
        "dataset": "HEROIC Muse 2 + Ahn Muse 2 controls",
        "scope": "Development replay, including previously inspected visits. Offline signatures only.",
        "protocol": protocol(),
        "enrolled": len(enrollment),
        "return_days": len(roster),
        "runs": runs,
        "same_returns_every_run": totals(stable, roster),
        "verified_pairs_every_run": sorted(stable),
        "controls": {
            group: {k: asdict(x) for k, x in counts.items()}
            for group, counts in controls.items()
        },
    }


def scan(data: Matrix, gallery: Gallery, owner: int | None, counts: stress.Counts) -> None:
    counts.slots += 1
    if len(data) < MIN_CLEAN:
        counts.short_slots += 1
        return
    centers = normalize(np.stack([x.mean(0) for x in gallery.sessions.values()]))
    cached = stress.epoch_features(data)
    fine = pair.epochs(data)
    for window in stress.windows(len(data)):
        n = window.stop - window.start
        counts.windows += 1
        counts.other_pairs += len(gallery.sessions) - int(owner is not None)
        views = stress.summarize(cached[window])
        try:
            sample = gallery.model.spatial._encode_blocks(views, n)
        except ValueError as error:
            if str(error) != "Outside Muse signal support":
                raise
            try:
                sample = gallery.model.combine(views, n, pair.summarize(fine[window]))
            except ValueError as exc:
                if str(exc) != "Outside Muse signal support":
                    raise
                sample = None
        if n == len(data):
            native = gallery.probe(data)
            if (sample is None) != (native is None):
                raise RuntimeError("Cached and native decisions differ")
            if native is not None:
                np.testing.assert_allclose(sample, native, atol=1e-11, rtol=1e-10)
        if sample is None:
            continue
        counts.accepted_windows += 1
        for p, score in zip(gallery.sessions, centers @ sample, strict=True):
            if p == owner:
                continue
            if not np.isfinite(score):
                raise ValueError("Invalid cosine")
            counts.scored_pairs += 1
            if counts.maximum_other_cosine is None or score > counts.maximum_other_cosine:
                counts.maximum_other_cosine = float(score)
            if score > stress.SCREEN:
                counts.flagged_pairs += 1
                for j in range(RUNS):
                    key = issue(gallery.sessions[p], CUTOFF)
                    counts.challenges += 1
                    counts.other_signatures[j] += int(
                        recover_probe(key.reopen(), key.device, sample)
                    )


def stress_report() -> dict[str, object]:
    check()
    enrollment, readings = baseline._recordings((1, 3, 4, 5))
    primary = Gallery.fit(enrollment)
    groups = {k: stress.Counts() for k in ("enrolled", "omitted", "external")}
    for excluded in PEOPLE:
        reduced = Gallery.fit({i: x for i, x in enrollment.items() if i != excluded})
        for (_, person), slots in readings.items():
            if person == excluded:
                for data in slots:
                    scan(data, primary, person, groups["enrolled"])
                    scan(data, reduced, None, groups["omitted"])
    for key in baseline._external():
        scan(ahn.load(*key), primary, None, groups["external"])
    return {
        "protocol": protocol(),
        "days": [1, 3, 4, 5],
        "groups": {k: asdict(x) for k, x in groups.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    result = stress_report() if args.stress else report()
    print(json.dumps(result, indent=2))
    if (
        any(any(row["other_signatures"]) for row in result["groups"].values())
        if args.stress
        else wrong_person_signed(result)
    ):
        raise SystemExit("A wrong-person signature verified")
