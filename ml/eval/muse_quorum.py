"""UNIVERSE development follow-up after observing portable errors. Offline signatures only."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np
from noha import muse_portable as model
from noha.encoder import Matrix

from data import muse, universe, universe_wild
from ml.eval import muse_portable as base
from ml.eval.sealed import Local

# Digest of the original portable report's complete, sorted protocol.sha256 mapping.
BASE_SHA256 = "0b4577746bc6cf839a2036cfc964f550ffb5aa46ede9d323a2e08b440af8b787"
MIN_RETURN = 2 * model.MIN_CLEAN


def _reading(epochs: Matrix, seen: set[bytes]) -> Matrix | None:
    # Register every source epoch once, even when the reading is too short.
    whole = base._describe(epochs, seen)
    if len(epochs) < MIN_RETURN:
        return None
    mid = len(epochs) // 2
    left, right = model.transform(epochs[:mid]), model.transform(epochs[mid:])
    if whole is None or any(
        part.shape != (model.WIDTH,) or not np.isfinite(part).all() for part in (left, right)
    ):
        raise ValueError("Invalid Muse descriptors")
    return np.stack([whole, left, right])


def _returns(capture: universe.Capture, seen: set[bytes]) -> base.Pair:
    usable = capture._usable()
    raw = capture.volts[:, : len(usable) * muse.SAMPLES].reshape(4, len(usable), muse.SAMPLES)
    clean = raw.transpose(1, 0, 2)[usable]
    mid = len(clean) // 2
    return _reading(clean[:mid], seen), _reading(clean[mid:], seen)


def _challenge(row: Local, a: Matrix, b: Matrix, probe: Matrix | None) -> base.Result:
    if probe is None:
        return base.Result.SHORT
    if probe.shape != (3, model.WIDTH):
        raise ValueError("Expected one complete reading and two subreadings")
    # Each row compares independently with the same enrollment. Only the complete
    # reading can enter the original single-probe check and signature verification.
    votes = np.asarray(model.matches(a, b, probe))
    if votes.shape != (3,) or votes.dtype.kind != "b":
        raise ValueError("Expected three boolean Muse decisions")
    if not votes.all():
        return base.Result.NO_MATCH
    return base._challenge(row, a, b, probe[0])


def _run(study: base.Study) -> base.Trials:
    trials: base.Trials = {}
    for owner, (a, b) in study.enrollment.items():
        if a is None or b is None:
            continue
        row = base.issue(np.stack([model.embedding(a), model.embedding(b)]), base.CUTOFF)
        first = {key: _challenge(row, a, b, pair[0]) for key, pair in study.returns.items()}
        row = row.restore()
        # A failed first reading must never hide a wrong-person signature on B.
        for key, pair in study.returns.items():
            trials[owner, *key] = first[key], _challenge(row, a, b, pair[1])
    return trials


def evaluate(captures: base.Captures, people: tuple[int, ...]) -> dict[str, Any]:
    study = base.Study({}, {}, {}, (2, 1))
    seen: set[bytes] = set()
    for person, (i, gap, lab, later) in zip(people, captures, strict=True):
        if i != person or gap <= 0 or (later.start.date() - lab.start.date()).days != gap:
            raise ValueError("Unexpected UNIVERSE roster or chronology")
        study.enrollment[i] = base._halves(lab, seen)
        study.returns[i, 2] = _returns(later, seen)
        study.gaps[i, 2] = gap
    runs = [_run(study) for _ in range(base.RUNS)]
    return base._summary(study, set(people), runs)


def protocol() -> dict[str, Any]:
    spec = base.protocol(False)
    if sha256(json.dumps(spec["sha256"], sort_keys=True).encode()).hexdigest() != BASE_SHA256:
        raise ValueError("Restore the original portable study files")
    spec["sha256"]["ml/eval/muse_quorum.py"] = sha256(Path(__file__).read_bytes()).hexdigest()
    spec["split"] = (
        "Development on both previously evaluated UNIVERSE cohorts. No held-out split."
    )
    spec["minimum_return_epochs_per_reading"] = MIN_RETURN
    spec["rule"] = (
        "Each chronological return reading and its two disjoint halves must all match. "
        "These comparisons share data. Only the whole reading enters the signing gate."
    )
    return spec


def report() -> dict[str, Any]:
    spec = protocol()
    sites = {
        "universe_lab": evaluate(base._labs(), universe.PEOPLE),
        "universe_wild": evaluate(universe_wild.pairs(), universe_wild.PEOPLE),
    }
    if protocol() != spec:
        raise ValueError("Evaluation inputs changed during the study")
    return {"scope": __doc__, "protocol": spec, "sites": sites}


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    result = report()
    print(json.dumps(result, indent=2, allow_nan=False))
    if base.wrong_match(result):
        raise SystemExit("A wrong-person match or signature occurred.")
