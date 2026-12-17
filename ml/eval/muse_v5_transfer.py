"""Repeat the HEROIC cohort protocol on the two independent Muse S return settings."""

import json
from datetime import timedelta
from hashlib import sha256

from noha import muse_v5

from data import universe, universe_wild
from ml.eval import muse_v5 as cohort
from ml.eval import wearable_dates


def wild():
    records = []
    pins = {}
    for _, a, b in universe_wild._sources():
        visits = []
        for pin in (a, b):
            stamp, _ = next(universe._rows(universe_wild._local(pin)))
            visits.append(stamp)
            records.append(
                wearable_dates.Recording(
                    pin.person, stamp + timedelta(seconds=universe.START), pin.file
                )
            )
            pins[pin.file] = pin
        if visits[0].date() >= visits[1].date():
            raise ValueError("Expected Lab1 before Wild")
    if len(pins) != 2 * len(universe_wild.PEOPLE):
        raise ValueError("Incomplete UNIVERSE field study")

    def read(record):
        data = universe_wild._local(pins[record.source])
        return universe._capture(data, extended=True).readings(True)

    return wearable_dates.evaluate(records, read, muse_v5)


def report():
    cohort.check()
    return {
        "scope": "Transfer of the cohort method. Each setting fits its own Lab1 roster.",
        "model": cohort.protocol(),
        "sha256": {
            name: sha256((cohort.ROOT / name).read_bytes()).hexdigest()
            for name in (
                "data/universe.py",
                "data/universe.json",
                "data/universe_wild.py",
                "data/universe_wild.json",
                "ml/eval/muse_v5_transfer.py",
            )
        },
        "lab": universe.evaluate(muse_v5, extended=True),
        "field": wild(),
    }


if __name__ == "__main__":
    result = report()
    print(json.dumps(result, indent=2))
    if any(wearable_dates.wrong_person_signed(result[name]) for name in ("lab", "field")):
        raise SystemExit("A wrong-person signature verified")
