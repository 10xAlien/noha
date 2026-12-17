"""Hold real eyes-open attempts and matcher logic fixed across offline gate experiments."""

import json
from pathlib import Path

from noha.matching import ENROLL, PROBE
from noha.permanence import features

from data import visits
from ml.eval import baseline, recovery, visit_recovery
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN, _windows
from ml.train import longitudinal, permanence

OUTPUT = Path(__file__).parents[1] / "metrics" / "short_recovery.json"


def report() -> dict[str, object]:
    """Fit and calibrate once per encoder. Issue one disposable signer per arm and owner."""
    if [*TRAIN, *CALIBRATION, *HELD_OUT] != list(range(1, 61)):
        raise ValueError("Unexpected subject partition")
    training = visits.cohort(TRAIN)
    new_projection = longitudinal.fit(longitudinal.extract(training, "open"))
    old_projection = permanence.fit(_windows(training, features))
    validation = visits.cohort(CALIBRATION)
    new = longitudinal.calibrate(
        "open", new_projection, longitudinal.extract(validation, "open")
    )
    old = visit_recovery.calibrate(old_projection, validation)
    test = visits.cohort(HELD_OUT)
    return {
        "mode": "replay",
        "dataset": "OpenNeuro ds004148",
        "scope": "First minute eyes open, sessions 1 and 3. No liveness or ledger.",
        "gate": "One enrollment per arm and participant with fresh random keys and projection.",
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "held_out_subjects": len(HELD_OUT),
        "calibration_far_target": baseline.FAR_TARGET,
        "enrollment_seconds": ENROLL,
        "probe_seconds": PROBE,
        "blocks_per_recording": recovery.BLOCKS,
        "measurements": {
            "longitudinal_legacy": recovery.evaluate(new, test, profile="legacy"),
            "longitudinal_drift_v1": recovery.evaluate(new, test, profile="drift-v1"),
            "visit_metric_drift_v1": recovery.evaluate(old, test, profile="drift-v1"),
        },
    }


if __name__ == "__main__":
    result = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print(f"Saved three randomized eyes-open comparisons to {OUTPUT.name}")
