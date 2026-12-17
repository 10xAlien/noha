"""Exhaust every contiguous Muse v4.1 slice in each clean slot without making a payment.

Run separately for development and confirmation. The similarity screen is an
offline audit statistic only. It never participates in authorization. Select
--verify to sign offline challenges for all above-threshold other-person pairs.
"""

import argparse
import json
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from pathlib import Path

import numpy as np
from noha import muse
from noha.encoder import Matrix, normalize
from noha.muse_v4_1 import MIN_CLEAN, OneDayMuse

from data import ahn, heroic, muse_single
from data import muse as muse_data
from ml.eval.muse import PEOPLE, RETURNS, RUNS, probe
from ml.eval.muse_controls import split
from ml.eval.muse_v4_1 import MANIFEST, check, issue
from ml.eval.recovery import recover_probe

SCREEN = 0.65


def epoch_features(volts: Matrix) -> Matrix:
    """Cache only epoch-local quantities. Recompute the trimmed mean for every slice."""
    if not muse_data.quality(volts).all():
        raise ValueError("Expected complete, clean Muse epochs")
    time = muse._TIME
    x = volts * 1e6
    x = x - x.mean(axis=-1, keepdims=True) - (x @ time)[..., None] * time / (time @ time)
    fft = np.fft.rfft(x[..., None, :] * muse._tapers(), axis=-1)[..., 8:160]
    y = fft.reshape(len(x), 4, 7, 38, 4).transpose(0, 3, 1, 2, 4).reshape(len(x), 38, 4, 28)
    cross = y @ y.conj().swapaxes(-1, -2) / 28
    eigenvalues, basis = np.linalg.eigh(cross)
    log_matrix = (
        basis * np.log(np.maximum(eigenvalues, 1e-7))[..., None, :]
    ) @ basis.conj().swapaxes(-1, -2)
    u, v = muse._UPPER
    i, j = muse._PAIRS
    power = np.diagonal(cross, axis1=-2, axis2=-1).real
    bipolar = power[..., i] + power[..., j] - 2 * cross.real[..., i, j]
    return np.concatenate(
        (
            log_matrix.real[..., u, v],
            muse._coherence(np.linalg.inv(cross + np.eye(4) * 1e-7)),
            muse._coherence(cross),
            log_matrix.imag[..., i, j],
            np.log(np.maximum(bipolar, 1e-7)),
        ),
        axis=-1,
    )


def _basis(n: int) -> Matrix:
    x = np.cos(np.pi / n * np.outer(np.arange(14), np.arange(n) + 0.5)) * np.sqrt(2 / n)
    x[0] /= np.sqrt(2)
    return x


_FULL = _basis(38)
_UPPER = _basis(24)


def summarize(epochs: Matrix) -> muse.Views:
    k = int(len(epochs) * 0.15)
    mean = np.sort(epochs, axis=0)[k : len(epochs) - k].mean(axis=0)
    projected = _FULL @ mean
    return (
        projected[:12, :10].ravel(),
        (_UPPER[:12] @ mean[13:37, :10]).ravel(),
        projected[:12, 10:16].ravel(),
        projected[:12, 16:22].ravel(),
        projected[:12, 22:28].ravel(),
        projected[2:, [0, 4, 7, 9]].ravel(),
        projected[:12, 28:].ravel(),
    )


def windows(count: int) -> Iterator[slice]:
    """Full slot first. Include the minimum width and the final possible start."""
    for width in range(count, MIN_CLEAN - 1, -1):
        for start in range(count - width + 1):
            yield slice(start, start + width)


@dataclass
class Counts:
    slots: int = 0
    short_slots: int = 0
    windows: int = 0
    accepted_windows: int = 0
    other_pairs: int = 0
    scored_pairs: int = 0
    maximum_other_cosine: float | None = None
    flagged_pairs: int = 0
    challenges: int = 0
    other_signatures: list[int] = field(default_factory=lambda: [0] * RUNS)


@dataclass
class Gallery:
    model: OneDayMuse
    sessions: dict[int, Matrix]
    centers: Matrix

    @classmethod
    def fit(cls, readings: dict[int, tuple[Matrix, Matrix]]) -> "Gallery":
        model = OneDayMuse.fit(list(readings.values()))
        sessions = {i: model.enroll(pair) for i, pair in readings.items()}
        centers = normalize(np.stack([pair.mean(axis=0) for pair in sessions.values()]))
        return cls(model, sessions, centers)

    def compare(self, sample: Matrix, owner: int | None, counts: Counts, verify: bool) -> None:
        counts.accepted_windows += 1
        for person, value in zip(self.sessions, self.centers @ sample, strict=True):
            if person == owner:
                continue
            counts.scored_pairs += 1
            cosine = float(value)
            if not np.isfinite(cosine):
                raise ValueError("Invalid cosine")
            if counts.maximum_other_cosine is None or cosine > counts.maximum_other_cosine:
                counts.maximum_other_cosine = cosine
            if cosine <= SCREEN:
                continue
            counts.flagged_pairs += 1
            if verify:
                for run in range(RUNS):
                    row = issue(self.sessions[person])
                    counts.challenges += 1
                    counts.other_signatures[run] += int(
                        recover_probe(row.reopen(), row.device, sample)
                    )


def screen(model: OneDayMuse, blocks: muse.Views, count: int) -> Matrix | None:
    try:
        return model._encode_blocks(blocks, count)
    except ValueError as exc:
        if str(exc) != "Outside Muse signal support":
            raise
        return None


def scan(
    epochs: Matrix, groups: list[tuple[Gallery, int | None, Counts]], verify: bool
) -> None:
    for gallery, _, counts in groups:
        counts.slots += 1
        if len(epochs) < MIN_CLEAN:
            counts.short_slots += 1
            if probe(gallery.model, epochs) is not None:
                raise RuntimeError("Short slot reached the encoder")
    if len(epochs) < MIN_CLEAN:
        return
    cached = epoch_features(epochs)
    for window in windows(len(epochs)):
        count = window.stop - window.start
        blocks = summarize(cached[window])
        if count == len(epochs):
            np.testing.assert_allclose(
                np.concatenate(blocks),
                np.concatenate(muse.features(epochs)),
                atol=1e-11,
                rtol=1e-10,
            )
        for gallery, owner, counts in groups:
            counts.windows += 1
            counts.other_pairs += len(gallery.sessions) - int(owner in gallery.sessions)
            sample = screen(gallery.model, blocks, count)
            if count == len(epochs):
                expected = probe(gallery.model, epochs)
                if (sample is None) != (expected is None):
                    raise RuntimeError("Cached and native guards disagree")
                if sample is not None:
                    np.testing.assert_allclose(sample, expected, atol=1e-11, rtol=1e-10)
            if sample is not None:
                gallery.compare(sample, owner, counts, verify)


def report(development: bool, verify: bool) -> dict[str, object]:
    check()
    catalog = ahn.catalog()
    people = {p for p, _ in catalog}
    if len(catalog) != 102 or len(people) != 27:
        raise ValueError("Incomplete external roster")
    dev = split(people)
    known, omitted, external = Counts(), Counts(), Counts()
    days = (1, 3) if development else RETURNS
    with heroic._source() as (archive, visits):
        if len(visits) != len(PEOPLE):
            raise ValueError("Incomplete HEROIC roster")
        enrollment = {i: muse_single.read(archive, visits[i - 1][1].path) for i in PEOPLE}
        primary = Gallery.fit(enrollment)
        for person in PEOPLE:
            reduced = Gallery.fit({i: pair for i, pair in enrollment.items() if i != person})
            for day in days:
                if day <= len(visits[person - 1]):
                    pair = muse_single.read(archive, visits[person - 1][day - 1].path)
                    for epochs in pair:
                        scan(
                            epochs, [(primary, person, known), (reduced, None, omitted)], verify
                        )
    if known.slots != (48 if development else 40) or known.windows != omitted.windows:
        raise ValueError("Unexpected return inventory")
    for person, task in catalog:
        if (person in dev) == development:
            scan(ahn.load(person, task), [(primary, None, external)], verify)
    return {
        "scope": "Every contiguous clean slice per slot. Windows overlap. No payments.",
        "split": "development" if development else "confirmation",
        "days": days,
        "manifest_sha256": sha256(MANIFEST.read_bytes()).hexdigest(),
        "evaluator_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "minimum_epochs": MIN_CLEAN,
        "verify_above_cosine": SCREEN,
        "challenges_per_flagged_pair": RUNS if verify else 0,
        "groups": {
            "enrolled": asdict(known),
            "omitted": asdict(omitted),
            "external": asdict(external),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["development", "confirmation"])
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    result = report(args.split == "development", args.verify)
    print(json.dumps(result, indent=2))
    if any(any(group["other_signatures"]) for group in result["groups"].values()):
        raise SystemExit("A wrong-person signature verified.")
