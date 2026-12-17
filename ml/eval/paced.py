"""A fixed short verification after a disjoint full heartbeat. Offline EEG replay."""

import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from noha.encoder import WINDOW, Matrix
from noha.matching import usable
from scipy.signal import resample_poly  # pyright: ignore[reportMissingTypeStubs,reportUnknownVariableType]

from data import visits
from ml.eval import crossday, sealed
from ml.eval.phase import CUTOFF
from ml.eval.recovery import recover_probe
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train import phase
from ml.train.phase import PhaseEncoder

OUTPUT = Path(__file__).parents[1] / "metrics" / "paced.local.json"
MINUTES = (1, 2, 3, 4, 5)
HEARTBEAT = 4
PROBE = 5
SHORT_SECONDS = 20
MIN_CLEAN = 4


def _prefix(person: int, minute: int, closed: bool) -> Matrix:
    """Check a cached minute, then crop at 500 Hz before the 160 Hz resampling filter."""
    stem = visits.stem(person, 3, closed=closed)
    manifest = visits.CLOSED_MANIFEST if closed else visits.MANIFEST
    pins = dict(line.split()[::-1] for line in manifest.read_text().splitlines())
    if minute > 1:
        extra = visits.REPEATS if minute <= 3 else visits.RETURN
        pins.update(dict(line.split()[::-1] for line in extra.read_text().splitlines()))

    def checked(name: str, limit: int) -> bytes:
        path = visits.CACHE / Path(name).name
        if path.is_symlink() or path.stat().st_size > limit:
            raise ValueError("Unexpected cached file")
        data = path.read_bytes()
        if sha256(data).hexdigest() != pins[name]:
            raise ValueError("Unexpected recording checksum")
        return data

    indices = visits.positions(checked(stem + "channels.tsv", 4096))
    suffix = "eeg.eeg" if minute == 1 else f"eeg.eeg.m{minute}"
    raw = checked(stem + suffix, visits.SIZE)
    if len(raw) != visits.SIZE:
        raise ValueError("Incomplete source minute")
    width = len(visits.CAP_CHANNELS)
    first = np.frombuffer(raw, dtype="<f4", count=SHORT_SECONDS * 500 * width)
    volts = first.reshape(-1, width)[:, indices].T.astype(np.float64) * 1e-6
    return resample_poly(volts, 8, 25, axis=1)


def short_read(model: PhaseEncoder, person: int, minute: int) -> Matrix | None:
    """Use only the leading 20 seconds of each session-three condition, without retries."""
    if person not in HELD_OUT or minute not in MINUTES:
        raise ValueError("Unknown evaluation participant or minute")
    pair = np.stack([_prefix(person, minute, closed) for closed in (False, True)])
    if not np.isfinite(pair).all() or np.array_equal(pair[0], pair[1]):
        return None
    clean = np.array(
        [all(usable(stream) for stream in block) for block in np.split(pair, 5, axis=-1)]
    )
    if clean.sum() < MIN_CLEAN:
        return None
    retained = pair[..., np.repeat(clean, WINDOW)]
    if np.array_equal(retained[0], retained[1]):
        return None
    try:
        return model.embed(retained)
    except (ValueError, np.linalg.LinAlgError):
        return None


@dataclass
class Counts:
    attempts: int = 0
    unusable: int = 0
    verified: int = 0

    def record(self, sample: Matrix | None, passed: bool) -> None:
        self.attempts += 1
        self.unusable += int(sample is None)
        self.verified += int(passed)

    def summary(self) -> dict[str, int]:
        return {**asdict(self), "failed": self.attempts - self.verified}


@dataclass
class Pair:
    attempts: int = 0
    either_unusable: int = 0
    heartbeat_only: int = 0
    probe_only: int = 0
    both_verified: int = 0
    neither_verified: int = 0

    def record(self, heartbeat: bool, probe: bool, unusable: bool) -> None:
        self.attempts += 1
        self.either_unusable += int(unusable)
        self.heartbeat_only += int(heartbeat and not probe)
        self.probe_only += int(probe and not heartbeat)
        self.both_verified += int(heartbeat and probe)
        self.neither_verified += int(not heartbeat and not probe)

    def summary(self) -> dict[str, int]:
        return {**asdict(self), "failed": self.attempts - self.both_verified}


def _check(owner: sealed.Local, sample: Matrix | None) -> bool:
    return sample is not None and recover_probe(owner.reopen(), owner.device, sample)


def verify(
    gallery: list[sealed.Local | None],
    short: dict[int, list[Matrix | None]],
    heartbeats: list[Matrix | None],
) -> dict[str, object]:
    """Verify both legs for every ordered pairing, with no early exit or retries."""
    n = len(gallery)
    if (
        n < 2
        or set(short) != set(MINUTES)
        or len(heartbeats) != n
        or any(len(rows) != n for rows in short.values())
    ):
        raise ValueError("Incomplete paced roster")
    kinds = ("genuine", "different")
    controls = {m: {key: Counts() for key in kinds} for m in MINUTES}
    totals = {key: Counts() for key in kinds}
    full = {key: Counts() for key in kinds}
    pairs = {key: Pair() for key in kinds}
    every = 0
    for i, owner in enumerate(gallery):
        if owner is None:
            continue
        hits = 0
        for j, heartbeat in enumerate(heartbeats):
            key = "genuine" if i == j else "different"
            for minute in MINUTES:
                sample = short[minute][j]
                if minute == PROBE:
                    # Independent leg counts require a probe even on a failed heartbeat.
                    # This very same probe also supplies the minute-five control.
                    first = _check(owner, heartbeat)
                    full[key].record(heartbeat, first)
                    passed = _check(owner.restore(), sample)
                    pairs[key].record(first, passed, heartbeat is None or sample is None)
                else:
                    passed = _check(owner, sample)
                controls[minute][key].record(sample, passed)
                totals[key].record(sample, passed)
                hits += int(i == j and passed)
        every += int(hits == len(MINUTES))
    failures = gallery.count(None)
    return {
        "enrollment_attempts": n,
        "enrolled": n - failures,
        "enrollment_failures": failures,
        "short_by_minute": {
            str(m): {key: controls[m][key].summary() for key in kinds} for m in MINUTES
        },
        "short_total": {key: totals[key].summary() for key in kinds},
        "genuine_every_short_read": every,
        "heartbeat": {key: full[key].summary() for key in kinds},
        "restored_probe": {key: controls[PROBE][key].summary() for key in kinds},
        "same_claimant_pair": {key: pairs[key].summary() for key in kinds},
        "genuine_including_enrollment_failures": {
            "short_opportunities": n * len(MINUTES),
            "short_failed": n * len(MINUTES) - totals["genuine"].verified,
            "heartbeat_opportunities": n,
            "heartbeat_failed": n - full["genuine"].verified,
            "restored_probe_opportunities": n,
            "restored_probe_failed": n - controls[PROBE]["genuine"].verified,
            "paired_opportunities": n,
            "paired_failed": n - pairs["genuine"].both_verified,
        },
    }


def report() -> dict[str, object]:
    if (TRAIN, CALIBRATION, HELD_OUT) != (range(1, 33), range(33, 45), range(45, 61)):
        raise ValueError("Unexpected paced partition")
    model = phase.train()
    (gallery,) = sealed.issue(model, CUTOFF, 1)
    heartbeats = [crossday.capture(model, s, 3, HEARTBEAT) for s in HELD_OUT]
    short = {m: [short_read(model, s, m) for s in HELD_OUT] for m in MINUTES}
    return {
        "mode": "replay",
        "scope": "Reused public EEG. Simulated timing across separate eye conditions. No liveness or ledger.",
        "dataset": "OpenNeuro ds004148",
        "model": "PhaseEncoder",
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "evaluation_subjects": len(HELD_OUT),
        "fixed_full_read_cutoff": CUTOFF,
        "issuances_per_owner": 1,
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "conditions": ["eyes open", "eyes closed"],
        "short_seconds_per_condition": SHORT_SECONDS,
        "minimum_clean_short_epochs": MIN_CLEAN,
        "heartbeat_seconds_per_condition": 60,
        "minimum_clean_heartbeat_epochs": crossday.MIN_CLEAN,
        "short_minutes": list(MINUTES),
        "heartbeat_minute": HEARTBEAT,
        "restored_probe_minute": PROBE,
        **verify(gallery, short, heartbeats),
    }


if __name__ == "__main__":
    payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload)
    print(payload, end="")
