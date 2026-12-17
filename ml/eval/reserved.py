"""Long day-one enrollment on 24 further Dortmund participants, with no refitting."""

import argparse
import json

import numpy as np
from noha import weighted
from noha.encoder import WINDOW, Matrix
from noha.extended import ExtendedEncoder
from noha.margin import MarginEncoder
from noha.recordings import load_mixed

from data import dortmund, dortmund_extended
from ml.eval import extended, independent, sealed

OUTPUT = independent.OUTPUT / "reserved.local.json"


def first_day(person: str, model: ExtendedEncoder) -> Matrix | None:
    readings = []
    for ordinal in (1, 2):
        pair = dortmund_extended.load(person, ordinal)
        epochs = pair.reshape(2, 4, 30, WINDOW)
        centered = epochs - epochs.mean(axis=-1, keepdims=True)
        try:
            readings.append(model.enroll(centered.reshape(pair.shape)))
        except ValueError as error:
            if str(error) != "Too little usable enrollment signal":
                raise
            return None
    return np.stack(readings)


def report(*, use_weighting: bool = False) -> dict[str, object]:
    people = dortmund_extended.PEOPLE
    if len(people) != 24 or len(set(people)) != 24 or set(people).intersection(dortmund.PEOPLE):
        raise ValueError("Overlapping or incomplete external roster")
    encoder = weighted.WeightedEncoder if use_weighting else ExtendedEncoder
    model = encoder(MarginEncoder(load_mixed()))
    galleries = extended.galleries_for(
        people, lambda person: first_day(person, model), independent.CUTOFF
    )
    probes = {
        label: [
            independent.embed(model, independent.clean(dortmund_extended.load(person, ordinal)))
            for person in people
        ]
        for label, ordinal in ((4, 3), (5, 4))
    }
    return {
        "mode": "replay",
        "scope": "New cohort. Site cutoff and enrollment procedure fixed before signal access. Offline signatures only.",
        "dataset": "OpenNeuro ds005385 v1.0.3",
        "model": type(model).__name__,
        "cutoff": independent.CUTOFF,
        "evaluation_subjects": len(people),
        "enrollment_seconds_per_condition_per_session": 120,
        "seconds_per_condition": 60,
        "enrollment": "First visit, pre and post",
        "return_labels": {"4": "Second visit, pre", "5": "Second visit, post"},
        "restore_before_label": 5,
        "runs": [sealed.verify(gallery, probes) for gallery in galleries],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weighted", action="store_true")
    args = parser.parse_args()
    output = OUTPUT.with_name("reserved-weighted.local.json") if args.weighted else OUTPUT
    payload = json.dumps(report(use_weighting=args.weighted), allow_nan=False, indent=2) + "\n"
    output.write_text(payload)
    print(payload, end="")
