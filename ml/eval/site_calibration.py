"""Measure helper strength on the 16 Dortmund development participants only."""

import json

import numpy as np
from noha.encoder import Matrix
from noha.margin import WEIGHTS, directions
from noha.recordings import load_mixed
from noha.vault import drift
from noha.vault.projection import WORD

from data import dortmund
from ml.eval.independent import clean

# The original pilot used mixed-v1 order, followed by rounded Margin weights.
_ORDER = (0, 3, 1, 4, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13)


def vector(person: str, ordinal: int) -> Matrix | None:
    if person not in dortmund.DEVELOPMENT:
        raise ValueError("Development recordings only")
    x = clean(dortmund.load(person, ordinal))
    if x is None:
        return None
    views = directions(load_mixed().embed(x))
    return np.concatenate([np.sqrt(round(WEIGHTS[i], 8)) * views[i] for i in _ORDER])


def report() -> list[dict[str, object]]:
    people = dortmund.DEVELOPMENT
    if len(set(people)) != 16 or set(people).intersection(dortmund.VALIDATION):
        raise ValueError("Unexpected development roster")
    records = [[vector(p, i) for i in (1, 2, 3, 4)] for p in people]
    owners: list[float] = []
    others: list[float] = []
    rows = []
    for draw in range(1, 6):
        for i, (first, second, _, _) in enumerate(records):
            if first is None or second is None:
                continue
            helper = drift.mask(np.stack([first, second]), np.zeros(WORD, np.uint8))
            for j, row in enumerate(records):
                for probe in row[2:]:
                    if probe is not None:
                        (owners if i == j else others).append(drift._confidence(helper, probe))
        rows.append(
            {
                "draws": draw,
                "owner_strength_p30_median": np.percentile(owners, [30, 50]).round(3).tolist(),
                "other_strength_p99_max": np.percentile(others, [99, 100]).round(3).tolist(),
            }
        )
    return rows


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
