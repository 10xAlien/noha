"""Site-adjusted ds007176 replication. Never calibrate on the final 13 participants."""

import argparse
import json
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from secrets import token_bytes

import numpy as np
from noha.encoder import Matrix, normalize
from noha.joint import DIMENSIONS, JointEncoder
from noha.vault import drift
from noha.vault.gate import Credential
from noha.vault.projection import WORD
from scipy.linalg import eigh

from data import holdout, longterm
from ml.eval import longterm as original
from ml.eval.sealed import Local

OUTPUT = Path(__file__).parents[1] / "metrics" / "holdout.local.json"
RIDGE = 3.0
CUTOFF = 1.20
RUNS = 3


@dataclass(frozen=True, repr=False)
class Adjustment:
    """Population moments of the development site, fixed before issuing credentials."""

    mean: Matrix
    transform: Matrix

    @classmethod
    def fit(cls, development: Matrix) -> "Adjustment":
        if (
            development.ndim != 3
            or development.shape[1:] != (4, DIMENSIONS)
            or len(development) < 2
            or not np.isfinite(development).all()
        ):
            raise ValueError("Expected four complete development visits per person")
        center = development.mean(axis=(0, 1))
        flat = development.reshape(-1, DIMENSIONS) - center
        covariance = flat.T @ flat / len(flat)
        ridge = RIDGE * np.trace(covariance) / DIMENSIONS
        if not ridge > 0:
            raise ValueError("No development variance")
        values, basis = eigh(covariance)
        return cls(center, (basis * (values + ridge) ** -0.5) @ basis.T)

    def apply(self, embeddings: Matrix) -> Matrix:
        return normalize((embeddings - self.mean) @ self.transform)


def development(model: JointEncoder) -> Matrix:
    """The entire first benchmark roster, with no exclusions and no new participants."""
    if len(longterm.PEOPLE) != 16 or not set(longterm.PEOPLE).isdisjoint(holdout.PEOPLE):
        raise ValueError("Unexpected development roster")
    values = []
    for person in longterm.PEOPLE:
        for ordinal in (1, 2, 3, 4):
            value = original._capture(model, longterm.load(person, ordinal))
            if value is None:
                raise ValueError("A frozen development reading was unavailable")
            values.append(value)
    return np.stack(values).reshape(16, 4, DIMENSIONS)


def check_development(readings: Matrix) -> dict[str, float]:
    """Recheck the locked rule with fresh random helpers, leaving each scored pair out."""
    genuine, different = [], []
    for i, j in combinations(range(len(readings)), 2):
        adjustment = Adjustment.fit(np.delete(readings, [i, j], axis=0))
        pair = adjustment.apply(readings[[i, j]])
        for owner, other in ((0, 1), (1, 0)):
            helper = drift.mask(pair[owner, :2], np.zeros(WORD, np.uint8))
            for scores, index in ((genuine, owner), (different, other)):
                scores.extend(drift._confidence(helper, probe) for probe in pair[index, 2:])
    return {
        "cutoff": CUTOFF,
        "different_max": max(different),
        "different_comparisons": len(different),
        "different_above_cutoff": sum(s >= CUTOFF for s in different),
        "repeated_genuine_comparisons": len(genuine),
        "repeated_genuine_above_cutoff": sum(s >= CUTOFF for s in genuine),
    }


def capture(
    model: JointEncoder, adjustment: Adjustment, person: str, ordinal: int
) -> Matrix | None:
    value = original._capture(model, holdout.load(person, ordinal))
    if value is None:
        return None
    try:
        return adjustment.apply(value)
    except ValueError:
        return None


def issue(model: JointEncoder, adjustment: Adjustment) -> tuple[list[list[Local | None]], int]:
    """Issue from V0 and V1 only. Never substitute a later visit for an unusable reading."""
    galleries: list[list[Local | None]] = [[] for _ in range(RUNS)]
    unusable = 0
    for person in holdout.PEOPLE:
        first, second = (capture(model, adjustment, person, ordinal) for ordinal in (1, 2))
        if first is None or second is None:
            for gallery in galleries:
                gallery.append(None)
            unusable += 1
            continue
        for gallery in galleries:
            device = token_bytes(32)
            try:
                credential = Credential.enroll(
                    np.stack([first, second]), device, profile=drift.DayProfile(CUTOFF)
                )
            except ValueError as error:
                if str(error) != "Insufficient reliable bits":
                    raise
                gallery.append(None)
                continue
            gallery.append(Local(device, credential.commitment, credential.sealed))
    return galleries, unusable


def report() -> dict[str, object]:
    holdout.manifest()
    model = original.train()
    adjustment = Adjustment.fit(development(model))
    galleries, unusable = issue(model, adjustment)
    returns = {
        k: [capture(model, adjustment, person, k) for person in holdout.PEOPLE] for k in (3, 4)
    }
    return {
        "mode": "replay",
        "scope": "Offline site-adjusted four-visit signatures. No liveness or ledger.",
        "source_dataset": "OpenNeuro ds004148",
        "external_dataset": "OpenNeuro ds007176 v1.0.2",
        "model": "JointEncoder",
        "training_subjects": 32,
        "site_development_subjects": len(longterm.PEOPLE),
        "evaluation_subjects": len(holdout.PEOPLE),
        "channels": list(longterm.CHANNELS),
        "reference": "FCz",
        "seconds_per_condition": 60,
        "conditions": ["eyes open", "eyes closed"],
        "enrollment_visit_ordinals": [1, 2],
        "probe_visit_ordinals": [3, 4],
        "restore_before_visit_ordinal": 4,
        "adjustment": "Center, regularized symmetric whitening, unit normalization",
        "ridge_in_mean_eigenvalues": RIDGE,
        "fixed_helper_cutoff": CUTOFF,
        "runs": [original.verify(gallery, unusable, returns) for gallery in galleries],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development-only", action="store_true")
    args = parser.parse_args()
    if args.development_only:
        print(json.dumps(check_development(development(original.train())), indent=2))
    else:
        payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(payload)
        print(payload, end="")
