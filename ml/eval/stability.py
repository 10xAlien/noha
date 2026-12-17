"""Count owners who pass the same return readings under every fresh credential."""

import json
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from multiprocessing import get_context
from secrets import token_bytes

import numpy as np
from noha import weighted
from noha.encoder import Matrix
from noha.extended import ExtendedEncoder
from noha.margin import MarginEncoder
from noha.recordings import load_mixed
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential
from numpy.typing import NDArray

from data import dortmund_extended as dortmund
from ml.eval import crossday, extended, independent, reserved
from ml.eval.recovery import recover_probe
from ml.eval.sealed import Local
from ml.eval.visits import HELD_OUT

ISSUANCES = 10
type Probes = list[list[Matrix | None]]
type Checks = tuple[NDArray[np.bool_], NDArray[np.int64]]


def issue(sessions: Matrix, cutoff: float) -> list[Local]:
    credentials = []
    for _ in range(ISSUANCES):
        key = token_bytes(32)
        record = Credential.enroll(sessions, key, profile=DayProfile(cutoff))
        credentials.append(Local(key, record.commitment, record.sealed))
    return credentials


def check(index: int, credentials: list[Local], probes: Probes) -> Checks:
    """Retain only owner outcomes and the count of other signatures in each issuance."""
    own = np.zeros((len(credentials), len(probes)), dtype=bool)
    others = np.zeros(len(credentials), dtype=np.int64)
    for draw, initial in enumerate(credentials):
        for step, readings in enumerate(probes):
            local = initial.restore() if step == len(probes) - 1 else initial
            for person, vector in enumerate(readings):
                if vector is None:
                    continue
                valid = recover_probe(local.reopen(), local.device, vector)
                if index == person:
                    own[draw, step] = valid
                else:
                    others[draw] += int(valid)
    return own, others


def summarize(rows: list[Checks], people: int) -> dict[str, object]:
    """Intersect by owner identity before counting. Never publish any individual result."""
    # Shape is issuance × enrolled owner × reading, preserving one fixed roster.
    owner = np.stack([outcomes for outcomes, _ in rows], axis=1)
    other = np.stack([counts for _, counts in rows]).sum(axis=0)
    draws, enrolled, readings = owner.shape
    if readings < 2 or enrolled > people or other.shape != (draws,):
        raise ValueError("Expected a complete draw for each enrollment")
    return {
        "participants": people,
        "enrolled": enrolled,
        "readings": readings,
        "issuances": draws,
        "owner_attempts_per_issuance": enrolled * readings,
        "other_attempts_per_issuance": enrolled * readings * (people - 1),
        "owner_verified": owner.sum((1, 2)).tolist(),
        "other_verified": other.tolist(),
        "owners_all": owner.all(axis=2).sum(axis=1).tolist(),
        "owners_final_pair": owner[:, :, -2:].all(axis=2).sum(axis=1).tolist(),
        "same_owners_all": int(owner.all((0, 2)).sum()),
        "same_owners_final_pair": int(owner[:, :, -2:].all((0, 2)).sum()),
    }


def evaluate(pool: ProcessPoolExecutor, *, external: bool) -> dict[str, object]:
    base = MarginEncoder(load_mixed())
    if external:
        model = ExtendedEncoder(base)
        cutoff = independent.CUTOFF
        sessions = [reserved.first_day(person, model) for person in dortmund.PEOPLE]
    else:
        model = weighted.WeightedEncoder(base)
        cutoff = weighted.CUTOFF
        sessions = [extended.first_day(person, model) for person in HELD_OUT]
    roster = [i for i, pair in enumerate(sessions) if pair is not None]
    people = len(sessions)
    credentials = list(pool.map(issue, (sessions[i] for i in roster), repeat(cutoff)))
    del sessions
    # The full gallery must be sealed before reading even the first probe.
    if external:
        probes = [
            [
                independent.embed(model, independent.clean(dortmund.load(person, slot)))
                for person in dortmund.PEOPLE
            ]
            for slot in (3, 4)
        ]
    else:
        probes = [
            [crossday.capture(model, person, 3, m) for person in HELD_OUT] for m in range(1, 6)
        ]
    rows = list(pool.map(check, roster, credentials, repeat(probes)))
    return {"model": type(model).__name__, "cutoff": cutoff, **summarize(rows, people)}


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as workers:
        results = {
            "public": evaluate(workers, external=False),
            "reserved": evaluate(workers, external=True),
        }
    payload = json.dumps(results, indent=2, allow_nan=False) + "\n"
    (independent.OUTPUT / "stability.local.json").write_text(payload)
    print(payload, end="")
