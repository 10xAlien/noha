"""Prospective site transfer with a locked operating point and genuine vault signatures."""

import argparse
import json
from pathlib import Path
from secrets import token_bytes
from typing import Literal

import numpy as np
from noha.crossday import EPOCHS, MIN_CLEAN, FourChannelEncoder
from noha.encoder import WINDOW, Matrix
from noha.margin import MarginEncoder
from noha.matching import usable
from noha.recordings import load_mixed
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import dortmund, heroic
from ml.eval import sealed

# The external profile is fixed before opening either validation cohort.
# The original within-study cutoff does not transfer across recording systems.
CUTOFF = 1.35
REPLICATES = 3
OUTPUT = Path(__file__).parents[1] / "metrics"
type Site = Literal["dortmund", "heroic"]
type Enrollment = tuple[Matrix, Matrix] | None


def clean(pair: Matrix) -> Matrix | None:
    """Remove DC per epoch and keep only aligned, usable intervals in both conditions."""
    if (
        pair.dtype.kind != "f"
        or pair.ndim != 3
        or pair.shape[:2] != (2, 4)
        or not 0 < pair.shape[2] <= EPOCHS * WINDOW
        or pair.shape[2] % WINDOW
        or not np.isfinite(pair).all()
        or np.array_equal(pair[0], pair[1])
    ):
        raise ValueError("Expected a finite pair of distinct resting conditions")
    epochs = pair.reshape(2, 4, -1, WINDOW)
    centered = epochs - epochs.mean(axis=-1, keepdims=True)
    valid = [
        all(usable(condition) for condition in interval)
        for interval in centered.transpose(2, 0, 1, 3)
    ]
    if sum(valid) < MIN_CLEAN:
        return None
    return centered[:, :, valid].reshape(2, 4, -1)


def split_first(pair: Matrix) -> Enrollment:
    """Muse has one pair per day. Separate whole, nonoverlapping epochs in time order."""
    x = clean(pair)
    if x is None:
        return None
    boundary = (x.shape[-1] // WINDOW // 2) * WINDOW
    return x[..., :boundary], x[..., boundary:]


def enroll(site: Site, index: int) -> Enrollment:
    if site == "heroic":
        return split_first(heroic.load(heroic.participants()[index], 1))
    person = dortmund.VALIDATION[index]
    first, second = (clean(dortmund.load(person, slot)) for slot in (1, 2))
    if first is None or second is None:
        return None
    return first, second


def probe(site: Site, index: int, slot: int) -> Matrix | None:
    if site == "heroic":
        return clean(heroic.load(heroic.participants()[index], slot + 2))
    return clean(dortmund.load(dortmund.VALIDATION[index], slot + 3))


def embed(model: FourChannelEncoder, x: Matrix | None) -> Matrix | None:
    if x is None:
        return None
    try:
        return model.embed(x)
    except (ValueError, np.linalg.LinAlgError):
        return None


def issue(enrollment: Enrollment, model: FourChannelEncoder) -> list[sealed.Local | None]:
    if enrollment is None:
        return [None] * REPLICATES
    first, second = (embed(model, eeg) for eeg in enrollment)
    if first is None or second is None or np.array_equal(first, second):
        return [None] * REPLICATES
    result: list[sealed.Local | None] = []
    for _ in range(REPLICATES):
        device = token_bytes(32)
        credential = Credential.enroll(
            np.stack([first, second]), device, profile=DayProfile(CUTOFF)
        )
        result.append(sealed.Local(device, credential.commitment, credential.sealed))
    return result


def run(site: Site) -> dict[str, object]:
    if site not in ("dortmund", "heroic"):
        raise ValueError("Unknown validation cohort")
    muse = site == "heroic"
    if (
        set(dortmund.DEVELOPMENT) & set(dortmund.VALIDATION)
        or len(set(dortmund.VALIDATION)) != 24
    ):
        raise ValueError("Unexpected validation roster")
    count = len(heroic.participants()) if muse else len(dortmund.VALIDATION)
    if muse and (
        count != 12 or any(len(heroic.days(person)) < 4 for person in heroic.participants())
    ):
        raise ValueError("Unexpected calendar days")
    model = MarginEncoder(load_mixed())
    # Seal every credential before loading even one later EEG recording.
    records = [issue(enroll(site, i), model) for i in range(count)]
    readings = {
        number: [embed(model, probe(site, i, j)) for i in range(count)]
        for j, number in enumerate((3, 4, 5) if muse else (4, 5))
    }
    runs = [sealed.verify(list(gallery), readings) for gallery in zip(*records, strict=True)]
    return {
        "mode": "replay",
        "scope": "Public EEG. Fresh random signing challenges, correct device even for other people. No ledger submissions.",
        "dataset": "HEROIC 11493897" if muse else "OpenNeuro ds005385 v1.0.3",
        "model": "MarginEncoder",
        "cutoff": CUTOFF,
        "evaluation_subjects": count,
        "enrollment": "Day 1 split into two whole-epoch halves"
        if muse
        else "First visit, pre and post",
        "return_labels": {"3": "Day 2", "4": "Day 3", "5": "Day 4"}
        if muse
        else {"4": "Second visit, pre", "5": "Second visit, post"},
        "restore_before_label": 5,
        "runs": runs,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", choices=("dortmund", "heroic"))
    args = parser.parse_args()
    report = run(args.site)
    payload = json.dumps(report, allow_nan=False, indent=2) + "\n"
    (OUTPUT / f"{args.site}.local.json").write_text(payload)
    print(payload, end="")
