"""Longer return readings. Pool evidence first, then make one decision per pair."""

import json
from pathlib import Path

from noha.crossday import Model
from noha.encoder import Matrix, normalize

from ml.eval import crossday, sealed
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train import joint

OUTPUT = Path(__file__).parents[1] / "metrics" / "pooled.local.json"
PAIRS = ((1, 2), (4, 5))


def combine(a: Matrix | None, b: Matrix | None) -> Matrix | None:
    """A missing constituent rejects the whole pair. Never retry a single reading."""
    if a is None or b is None:
        return None
    return normalize((a + b) / 2)


def calibrate(model: Model) -> dict[str, float]:
    records = crossday.collect(model, CALIBRATION)
    pooled = []
    for person, record in zip(CALIBRATION, records, strict=True):
        second = crossday.capture(model, person, 3, 2)
        pooled.append(crossday.Record(record.enrollment, (combine(record.probes[0], second),)))
    return sealed.fit_cutoff(pooled)


def report() -> dict[str, object]:
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    model = joint.train()
    calibration = calibrate(model)
    galleries = sealed.issue(model, calibration["cutoff"], 3)
    probes = {
        end: [
            combine(
                crossday.capture(model, person, 3, start),
                crossday.capture(model, person, 3, end),
            )
            for person in HELD_OUT
        ]
        for start, end in PAIRS
    }
    return {
        "mode": "replay",
        "dataset": "OpenNeuro ds004148",
        "scope": "Exploratory longer joint-encoder probes. Reuses the same participants and samples.",
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "paired_minutes_by_end": {str(b): [a, b] for a, b in PAIRS},
        "seconds_per_condition": 120,
        "restore_before_second_pair": True,
        "evaluation_subjects": len(HELD_OUT),
        "calibration": calibration,
        "runs": [sealed.verify(gallery, probes, confirmation=(2, 5)) for gallery in galleries],
    }


if __name__ == "__main__":
    payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload)
    print(payload, end="")
