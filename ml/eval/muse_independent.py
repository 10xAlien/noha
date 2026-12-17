"""Test the single-date Muse algorithm on two cross-day cap cohorts and same-day Muse 2 EEG."""

import argparse
import json
from collections.abc import Callable
from functools import cache
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from secrets import token_bytes
from types import ModuleType
from typing import Any

import numpy as np
from noha import muse_v4
from noha.encoder import Matrix
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential
from scipy.signal import resample_poly

from data import ahn, dortmund, dortmund_extended, muse, visits
from ml.eval.muse import ROOT, RUNS, probe
from ml.eval.muse_controls import split
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local

# Never use the network-enabled loaders. A cache miss or a broken pin stops this study.
VISIT_PINS = (
    visits.MANIFEST,
    visits.CLOSED_MANIFEST,
    visits.REPEATS,
    visits.ENROLLMENT,
    visits.RETURN,
)
# Each slot has two minutes per eye condition. Session 3 minute 3 separates the two probes.
MONTH_SLOTS = ((1, (1, 2)), (2, (1, 2)), (3, (1, 2)), (3, (4, 5)))
MONTH_PEOPLE = tuple(range(45, 61))
type Pair = tuple[Matrix, Matrix]
type Gallery = dict[int, Local]


def _checked(path: Path, digest: str, size: int | None = None) -> bytes:
    if path.is_symlink() or not path.is_file() or (size and path.stat().st_size != size):
        raise ValueError(f"Missing or incomplete local recording: {path.name}")
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch: {path.name}")
    return data


@cache
def _month_pins() -> dict[str, str]:
    pins: dict[str, str] = {}
    for manifest in VISIT_PINS:
        for line in manifest.read_text().splitlines():
            digest, name = line.split()
            if pins.setdefault(name, digest) != digest:
                raise ValueError("Conflicting ds004148 checksum pins")
    signals = [digest for name, digest in pins.items() if "eeg.eeg" in name]
    if len(set(signals)) != len(signals):
        raise ValueError("Overlapping ds004148 recordings")
    return pins


def _epochs(minute: Matrix, rate: int) -> Matrix:
    """Resample one minute in isolation and apply the native four-channel quality checks."""
    if minute.shape != (4, 60 * rate) or not np.isfinite(minute).all():
        raise ValueError("Expected four finite channels for one minute")
    # Cap recordings can carry large static offsets. The encoder also detrends each epoch.
    centered = minute - minute.mean(axis=-1, keepdims=True)
    sampled = resample_poly(centered, muse.HZ, rate, axis=-1, padtype="line")
    epochs = sampled.reshape(4, 15, muse.SAMPLES).transpose(1, 0, 2)
    return epochs[muse.quality(epochs).all(axis=1)]


def month(person: int, slot: int) -> Matrix:
    if person not in MONTH_PEOPLE or slot not in range(1, 5):
        raise ValueError("Unknown ds004148 recording")
    session, minutes = MONTH_SLOTS[slot - 1]
    parts = []
    pins = _month_pins()
    for closed in (False, True):
        stem = visits._prefix(person, session, closed)
        table = stem + "channels.tsv"
        header = _checked(visits.CACHE / Path(table).name, pins[table])
        positions = visits.positions(header, full=True)
        channels = [positions[visits.CAP_CHANNELS.index(ch)] for ch in visits.CHANNELS]
        fpz = positions[visits.CAP_CHANNELS.index("Fpz")]
        for m in minutes:
            name = stem + "eeg.eeg" + (f".m{m}" if m > 1 else "")
            raw = _checked(visits.CACHE / Path(name).name, pins[name], visits.SIZE)
            cap = np.frombuffer(raw, dtype="<f4").reshape(60 * 500, 61)
            values = cap[:, channels].astype(np.float64) - cap[:, fpz, None]
            parts.append(_epochs(values.T * 1e-6, 500))
    return np.concatenate(parts)


def years(index: int, slot: int) -> Matrix:
    source = dortmund_extended
    if index not in range(len(source.PEOPLE)) or slot not in range(1, 5):
        raise ValueError("Unknown Dortmund recording")
    person = source.PEOPLE[index]
    minutes = 2 if slot <= 2 else 1
    pins = source.manifest()
    parts = []
    for condition in dortmund.CONDITIONS:
        name = source.path_for(person, slot, condition)
        path = source.CACHE / (Path(name).stem + ".f32")
        raw = _checked(path, pins[name].compact, minutes * dortmund.COMPACT)
        cap = np.frombuffer(raw, dtype="<f4").reshape(minutes, 4, dortmund.SAMPLES)
        parts.extend(_epochs(minute.astype(np.float64), 160) for minute in cap)
    return np.concatenate(parts)


def _chronology(files: dict[str, Path]) -> tuple[str, ...]:
    """Read timing metadata only. ahn.load verifies each complete EDF before signal use."""
    dates = set()
    starts = []
    for task, path in files.items():
        if path.is_symlink() or not path.is_file():
            raise ValueError("Missing local Ahn EDF")
        with path.open("rb") as source:
            header = source.read(184)
        dates.add(header[168:176])
        h, m, s = map(int, header[176:184].split(b"."))
        starts.append((3600 * h + 60 * m + s, task))
    starts.sort()
    if (
        len(dates) != 1
        or len(starts) != 4
        or any(b[0] - a[0] < 184 for a, b in pairwise(starts))
    ):
        raise ValueError("Expected four nonoverlapping same-date Ahn recordings")
    return tuple(task for _, task in starts)


def same_day(profile: ModuleType) -> dict[str, Any]:
    """Keep complete recordings in the original Ahn confirmation split."""
    catalog = ahn.catalog()
    people = {p for p, _ in catalog}
    confirmation = people - split(people)
    order = {}
    for person in sorted(confirmation):
        tasks = {task for p, task in catalog if p == person}
        if tasks == {"BT", "EB", "MVC", "MVO"}:
            files = {task: ahn.CACHE / f"{person:02d}-{task}.edf" for task in tasks}
            order[person] = _chronology(files)
    if len(confirmation) != 18 or len(order) != 15:
        raise ValueError("Unexpected independent Ahn roster")

    def load(person: int, slot: int) -> Matrix:
        return ahn.load(person, order[person][slot - 1])

    return {
        "incomplete": len(confirmation - order.keys()),
        **evaluate(profile, tuple(order), load),
    }


def issue(sessions: Matrix, cutoff: float) -> Local:
    device = token_bytes(32)
    credential = Credential.enroll(sessions, device, profile=DayProfile(cutoff))
    row = Local(device, credential.commitment, credential.sealed)
    if not recover_probe(row.reopen(), row.device, sessions[0]):
        raise RuntimeError("Positive signature control failed")
    return row


def challenges(
    gallery: Gallery, probes: dict[int, list[Matrix | None]]
) -> tuple[dict[str, Any], set[int]]:
    """Count all probes, including other-person attempts by people who could not enroll."""
    both = set(gallery)
    readings = {}
    for index, label in enumerate(("A", "B")):
        if index:
            gallery = {owner: row.restore() for owner, row in gallery.items()}
        accepted = set()
        other_verified = refused_owner = refused_other = 0
        for person, pair in probes.items():
            sample = pair[index]
            if sample is None:
                refused_owner += int(person in gallery)
                refused_other += len(gallery) - int(person in gallery)
                continue
            for owner, row in gallery.items():
                if recover_probe(row.reopen(), row.device, sample):
                    if owner == person:
                        accepted.add(owner)
                    else:
                        other_verified += 1
        both &= accepted
        readings[label] = {
            "owner_verified": len(accepted),
            "owner_attempts": len(gallery),
            "owner_rejected_before_gate": refused_owner,
            "other_verified": other_verified,
            "other_attempts": (len(probes) - 1) * len(gallery),
            "other_rejected_before_gate": refused_other,
        }
    return {"readings": readings, "both": len(both)}, both


def evaluate(
    profile: ModuleType, roster: tuple[int, ...], load: Callable[[int, int], Matrix]
) -> dict[str, Any]:
    enrollment: dict[int, Pair] = {}
    for person in roster:
        pair = load(person, 1), load(person, 2)
        if min(map(len, pair)) >= profile.MIN_CLEAN:
            enrollment[person] = pair
    model = profile.OneDayMuse.fit(list(enrollment.values()))
    sessions = {person: model.enroll(pair) for person, pair in enrollment.items()}
    galleries = [
        {person: issue(x, profile.CUTOFF) for person, x in sessions.items()}
        for _ in range(RUNS)
    ]
    # No probe is opened before the model and every credential have been fitted on day one.
    probes = {
        person: [probe(model, load(person, slot)) for slot in (3, 4)] for person in roster
    }
    runs = []
    stable = set(enrollment)
    for gallery in galleries:
        run, passed = challenges(gallery, probes)
        runs.append(run)
        stable &= passed
    return {
        "people": len(roster),
        "enrolled": len(enrollment),
        "both_every_run": len(stable),
        "runs": runs,
    }


def protocol(profile: ModuleType) -> dict[str, Any]:
    sources = (
        *VISIT_PINS,
        dortmund_extended.MANIFEST,
        ROOT / "data/ahn.py",
        ROOT / "data/dortmund_extended.py",
        ROOT / "data/visits.py",
        ROOT / "ml/eval/muse.py",
        ROOT / "ml/eval/muse_controls.py",
        ROOT / "ml/eval/recovery.py",
        ROOT / "ml/eval/sealed.py",
        Path(__file__),
        Path(profile.__file__).resolve(),
        ROOT / "data/muse.py",
        ROOT / "services/neuro/noha/muse.py",
        ROOT / "services/neuro/noha/muse_consensus.py",
        ROOT / "services/neuro/noha/muse_v4.py",
        ROOT / "services/neuro/noha/vault/drift.py",
        ROOT / "services/neuro/noha/vault/gate.py",
    )
    return {
        "profile": profile.__name__,
        "cutoff": profile.CUTOFF,
        "minimum_clean_epochs": profile.MIN_CLEAN,
        "runs": RUNS,
        "restore_before": "B",
        "ahn_source_manifest_sha256": ahn.MANIFEST_SHA256,
        "sha256": {
            str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest()
            for p in dict.fromkeys(sources)
        },
    }


def report(profile: ModuleType) -> dict[str, Any]:
    return {
        "scope": "Separate day-one fits. Cap data spans dates. Ahn is same-day Muse 2. Offline signatures only.",
        "protocol": protocol(profile),
        "sites": {
            "ds004148": evaluate(profile, MONTH_PEOPLE, month),
            "ds005385": evaluate(profile, tuple(range(len(dortmund_extended.PEOPLE))), years),
            "ahn_same_day": same_day(profile),
        },
    }


def wrong_person_signed(result: dict[str, Any]) -> bool:
    return any(
        reading["other_verified"]
        for site in result["sites"].values()
        for run in site["runs"]
        for reading in run["readings"].values()
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="Evaluate the original v4")
    args = parser.parse_args()
    if args.baseline:
        profile, version = muse_v4, "v4"
    else:
        from noha import muse_v4_1

        profile, version = muse_v4_1, "v4.1"
    result = report(profile)
    output = ROOT / "ml" / "metrics" / f"muse-{version}-independent.local.json"
    output.write_text(json.dumps(result, indent=2) + "\n")
    for name, site in result["sites"].items():
        print(name, "both every run", site["both_every_run"], "of", site["people"])
    if wrong_person_signed(result):
        raise SystemExit("A wrong-person signature verified. Inspect the report.")
