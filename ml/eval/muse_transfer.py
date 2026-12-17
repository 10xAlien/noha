"""Repeat the Muse v4.2 transfer tests with the frozen encoder."""

import argparse
import json
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np
from noha import muse_v4_2
from noha.encoder import Matrix

from data import muse, universe
from ml.eval import muse_independent, wearable_dates


def alternate(samples: Matrix) -> Matrix:
    """Lay out whole odd and even epochs for the evaluator's floor(n/2) split."""
    count = samples.shape[1] // muse.SAMPLES
    complete = samples[:, : count * muse.SAMPLES].reshape(4, count, muse.SAMPLES)
    return np.concatenate((complete[:, 1::2], complete[:, ::2]), axis=1).reshape(4, -1)


def interleaved() -> dict[str, Any]:
    """Exploratory replay with alternating disjoint four-second intervals on each date."""
    dated = universe.visits()
    sources = {pin.file: pin for pin, _ in dated}
    records = [
        wearable_dates.Recording(
            pin.person, stamp + timedelta(seconds=universe.START), pin.file
        )
        for pin, stamp in dated
    ]

    def load(row: wearable_dates.Recording) -> Matrix:
        return alternate(universe.load(sources[row.source], extended=True).readings(True))

    result = wearable_dates.evaluate(records, load, muse_v4_2)
    result["dataset"] = "UNIVERSE Muse S · Zenodo 10371068"
    result["acquisition"] = {
        "manifest_sha256": sha256(universe.MANIFEST.read_bytes()).hexdigest(),
        "reader_sha256": sha256(Path(universe.__file__).read_bytes()).hexdigest(),
        "split_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "split": "Alternating disjoint clean epochs. Exploratory. A and B span the same visit.",
        "start_second": universe.START,
        "end_exclusive": "last complete row in prefix",
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interleaved", action="store_true")
    args = parser.parse_args()
    if args.interleaved:
        report = interleaved()
        wrong = wearable_dates.wrong_person_signed(report)
    else:
        report = muse_independent.report(muse_v4_2)
        wrong = muse_independent.wrong_person_signed(report)
    print(json.dumps(report, indent=2))
    if wrong:
        raise SystemExit("A wrong-person signature verified.")
