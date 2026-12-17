"""Two-minute first-day sessions. Later readings and their quality gate remain unchanged."""

import argparse
import json
from collections.abc import Callable, Sequence
from pathlib import Path
from secrets import token_bytes

import numpy as np
from noha import weighted
from noha.extended import CUTOFF, ExtendedEncoder
from noha.margin import MarginEncoder
from noha.recordings import load_mixed
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential

from data import visits
from ml.eval import crossday, sealed
from ml.eval.visits import HELD_OUT

OUTPUT = Path(__file__).parents[1] / "metrics" / "extended.local.json"


def first_day(person: int, model: ExtendedEncoder) -> np.ndarray | None:
    sessions = []
    for session in (1, 2):
        conditions = []
        for closed in (False, True):
            first = (
                visits.load(person, session, closed=closed)
                if session == 1
                else visits.repeat(person, session, 1, closed=closed)
            )
            second = visits.repeat(person, session, 2, closed=closed)
            conditions.append(np.concatenate([first, second], axis=-1))
        try:
            sessions.append(model.enroll(np.stack(conditions)))
        except ValueError as e:
            if str(e) != "Too little usable enrollment signal":
                raise
            return None
    return np.stack(sessions)


def galleries_for[T](
    people: Sequence[T], encode: Callable[[T], np.ndarray | None], cutoff: float
) -> list[list[sealed.Local | None]]:
    """Create all three independent sets of vaults before reading any return signals."""
    galleries: list[list[sealed.Local | None]] = [[], [], []]
    for person in people:
        sessions = encode(person)
        for gallery in galleries:
            if sessions is None:
                gallery.append(None)
                continue
            key = token_bytes(32)
            try:
                record = Credential.enroll(sessions, key, profile=DayProfile(cutoff))
            except ValueError as error:
                if str(error) != "Insufficient reliable bits":
                    raise
                gallery.append(None)
                continue
            gallery.append(sealed.Local(key, record.commitment, record.sealed))
    return galleries


def report(*, use_weighting: bool = False) -> dict[str, object]:
    encoder = weighted.WeightedEncoder if use_weighting else ExtendedEncoder
    model = encoder(MarginEncoder(load_mixed()))
    cutoff = weighted.CUTOFF if use_weighting else CUTOFF
    galleries = galleries_for(HELD_OUT, lambda person: first_day(person, model), cutoff)
    probes = {m: [crossday.capture(model, p, 3, m) for p in HELD_OUT] for m in range(1, 6)}
    return {
        "mode": "replay",
        "scope": "Reused public recordings. Longer enrollment. Offline verification only.",
        "model": type(model).__name__,
        "training_subjects": 32,
        "calibration_subjects": 12,
        "dataset": "OpenNeuro ds004148",
        "evaluation_subjects": len(HELD_OUT),
        "conditions": ["open", "closed"],
        "seconds_per_condition": 60,
        "enrollment_seconds_per_condition_per_session": 120,
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "restore_before_minute": 5,
        "cutoff": cutoff,
        "runs": [sealed.verify(g, probes) for g in galleries],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weighted", action="store_true")
    args = parser.parse_args()
    output = OUTPUT.with_name("weighted.local.json") if args.weighted else OUTPUT
    payload = json.dumps(report(use_weighting=args.weighted), indent=2, allow_nan=False) + "\n"
    output.write_text(payload)
    print(payload, end="")
