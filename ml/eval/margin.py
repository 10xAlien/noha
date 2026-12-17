"""Reproduce the single-reading cross-day margin benchmark or its calibration."""

import argparse
import json
from pathlib import Path

from noha.margin import CUTOFF, MarginEncoder
from noha.recordings import load_mixed

from ml.eval import crossday, sealed
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN

OUTPUT = Path(__file__).parents[1] / "metrics" / "margin.local.json"


def report() -> dict[str, object]:
    if TRAIN != range(1, 33) or CALIBRATION != range(33, 45) or HELD_OUT != range(45, 61):
        raise ValueError("Unexpected participant partitions")
    model = MarginEncoder(load_mixed())
    galleries = sealed.issue(model, CUTOFF, 3)
    probes = {
        minute: [crossday.capture(model, person, 3, minute) for person in HELD_OUT]
        for minute in range(1, 6)
    }
    return {
        "mode": "replay",
        "scope": "Reused public recordings. Cross-day signatures only. No payments or liveness.",
        "dataset": "OpenNeuro ds004148",
        "model": type(model).__name__,
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "evaluation_subjects": len(HELD_OUT),
        "conditions": ["open", "closed"],
        "seconds_per_condition": 60,
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "restore_before_minute": 5,
        "calibration": {
            "cutoff": CUTOFF,
            "draws": 5,
            "comparisons": 660,
            "accepted": 6,
        },
        "runs": [sealed.verify(gallery, probes) for gallery in galleries],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibration-only", action="store_true")
    if parser.parse_args().calibration_only:
        calibration = sealed.calibrate(MarginEncoder(load_mixed()))
        print(json.dumps(calibration, indent=2, allow_nan=False))
    else:
        payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(payload)
        print(payload, end="")
