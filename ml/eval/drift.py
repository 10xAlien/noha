"""Training-only sign drift. No signing, model export, downloads or test subjects."""

import json
from secrets import token_bytes
from unittest.mock import patch

import numpy as np
from noha.encoder import Matrix, normalize
from noha.matching import usable
from noha.permanence import features
from noha.vault import projection

from data import visits
from ml.eval.visits import TRAIN
from ml.train.permanence import fit

PROFILES: tuple[projection.Profile, ...] = ("legacy", "drift-v1")


def _differences(profile: projection.Profile, sessions: Matrix, probes: Matrix) -> Matrix:
    """For each enrollment compare one masked word to every second-visit candidate."""
    distances = np.empty((len(sessions), len(probes), 4), dtype=np.float64)
    for i, blocks in enumerate(sessions):
        secret = bytearray(token_bytes(32))
        try:
            helper = projection.commit(blocks, secret, profile=profile)
            word = projection.encode(secret)
        finally:
            secret[:] = bytes(32)
        try:
            for j, person in enumerate(probes):
                for k, probe in enumerate(person):
                    candidate = projection.unmask(helper, probe)
                    distances[i, j, k] = np.count_nonzero(word != candidate)
                    candidate.fill(0)
        finally:
            word.fill(0)
    return distances


def _summary(errors: Matrix) -> dict[str, float]:
    return {
        "trials": int(errors.size),
        "median_errors": float(np.median(errors)),
        "within_30_errors": int(np.count_nonzero(errors <= 30)),
    }


def report() -> dict[str, object]:
    """Characterize the training distribution only, including cross-person overlap."""
    if TRAIN != range(1, 33):
        raise ValueError("Only ds004148 training subjects 01–32 are permitted here")
    with patch.object(
        visits, "fetch", side_effect=FileNotFoundError("Training cache required")
    ):
        raw = visits.cohort(TRAIN)
    x = np.asarray([[features(v) for v in pair] for pair in raw])
    embeddings = fit(x).project(x)
    good = np.array([usable(pair[0]) for pair in raw])
    if good.sum() < 2:
        raise ValueError("Insufficient usable training enrollments")
    blocks = normalize(embeddings.reshape(len(TRAIN), 2, 3, 5, -1).mean(axis=3))
    pooled = normalize(embeddings.mean(axis=2))
    probes = np.concatenate((blocks[:, 1], pooled[:, 1, None]), axis=1)
    same = np.eye(len(TRAIN), dtype=bool)[good]
    cosine = np.einsum("id,jkd->ijk", pooled[good, 0], probes)
    rows: dict[str, object] = {}
    for profile in PROFILES:
        errors = _differences(profile, blocks[good, 0], probes)
        for arm, mask in (("same", same), ("different", ~same)):
            rows[f"{profile}_{arm}_20s"] = _summary(errors[mask, :3])
            rows[f"{profile}_{arm}_60s"] = _summary(errors[mask, 3])
            moderate = (cosine >= 0.35) & (cosine <= 0.65) & mask[..., None]
            if moderate.any():
                rows[f"{profile}_{arm}_moderate"] = _summary(errors[moderate])
    return {
        "mode": "replay",
        "scope": "VisitMetric training subjects only. Pre-BCH distances, no authorizations.",
        "enrollments": int(good.sum()),
        "enrollment_quality_failures": int((~good).sum()),
        "moderate_cosine": [0.35, 0.65],
        "measurements": rows,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
