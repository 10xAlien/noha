"""Recompute the ExtendedEncoder follow-up cutoff on participants 33 to 44 only."""

import json
from math import floor

import numpy as np
from noha.margin import MarginEncoder
from noha.recordings import load_mixed
from noha.vault import drift
from noha.vault.projection import WORD
from noha.weighted import WeightedEncoder

from ml.eval import crossday, extended
from ml.eval.visits import CALIBRATION

DRAWS = 3
TARGET = 0.01


def calibrate() -> dict[str, object]:
    if CALIBRATION != range(33, 45):
        raise ValueError("Unexpected participants for calibration")
    model = WeightedEncoder(MarginEncoder(load_mixed()))
    records = [extended.first_day(person, model) for person in CALIBRATION]
    probes = [
        (i, crossday.capture(model, person, 3, minute))
        for i, person in enumerate(CALIBRATION)
        for minute in (1, 2)
    ]
    draws: list[dict[str, float | int]] = []
    for _ in range(DRAWS):
        strengths: list[float] = []
        scheduled = 0
        for i, enrollment in enumerate(records):
            if enrollment is None:
                continue
            helper = drift.mask(enrollment, np.zeros(WORD, np.uint8))
            for j, probe in probes:
                if i == j:
                    continue
                scheduled += 1
                if probe is not None:
                    strengths.append(drift._confidence(helper, probe))
        if not strengths:
            raise ValueError("No cross-person calibration probes")
        allowed = floor(len(strengths) * TARGET)
        third = sorted(strengths, reverse=True)[allowed]
        draws.append(
            {
                "scheduled": scheduled,
                "usable": len(strengths),
                "allowed": allowed,
                "excluded_strength": third,
            }
        )
    highest = max(d["excluded_strength"] for d in draws)
    return {
        "participants": len(CALIBRATION),
        "enrolled": sum(r is not None for r in records),
        "return_minutes": [1, 2],
        "target": TARGET,
        "draws": draws,
        "cutoff": (floor(highest * 100) + 1) / 100,
    }


if __name__ == "__main__":
    print(json.dumps(calibrate(), indent=2, allow_nan=False))
