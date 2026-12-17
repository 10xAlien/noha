"""Development-only comparison of the original paired encoder and the joint encoder."""

import json
from collections.abc import Iterator

import numpy as np
from noha.encoder import Matrix
from numpy.typing import NDArray

from ml.eval import baseline
from ml.train import joint, longitudinal

SEED = 1349
REPEATS = 8
type Indices = NDArray[np.int64]


def partitions() -> Iterator[Indices]:
    """The first partition is consecutive. Later partitions permute the same indices."""
    ids = np.arange(32, dtype=np.int64)
    rng = np.random.default_rng(SEED)
    yield ids.reshape(4, 8)
    for _ in range(REPEATS - 1):
        yield rng.permutation(ids).reshape(4, 8)


def _rates(scores: list[baseline.Trials]) -> dict[str, float]:
    pooled = baseline.Trials(
        np.concatenate([s.genuine.ravel() for s in scores]),
        np.concatenate([s.impostor.ravel() for s in scores]),
    )
    # A point on the pooled development ROC. Never exported as a model cutoff.
    cutoff = pooled.cutoff()
    return {
        "tar": float(np.mean(pooled.genuine >= cutoff)),
        "far": float(np.mean(pooled.impostor >= cutoff)),
        "eer": pooled.equal_error_rate(),
        "genuine_mean_cosine": float(pooled.genuine.mean()),
        "impostor_mean_cosine": float(pooled.impostor.mean()),
    }


def compare(opened: Matrix, closed: Matrix, folds: Indices) -> dict[str, dict[str, float]]:
    """Each validation gallery uses the eight identities excluded from fitting."""
    if (
        opened.shape != closed.shape
        or len(opened) != 32
        or folds.shape != (4, 8)
        or not np.array_equal(np.sort(folds.ravel()), np.arange(32))
    ):
        raise ValueError("Expected exactly four disjoint groups of eight participants")
    paired = 0.4 * opened + 0.6 * closed
    reference, combined = [], []
    for test in folds:
        fit = np.delete(np.arange(32), test)
        previous = longitudinal.fit(paired[fit])
        reference.append(longitudinal.trials(previous, paired[test], 60))
        encoder = joint.fit(opened[fit], closed[fit])
        vectors = encoder.pool(opened[test], closed[test])
        scores = vectors[:, 1] @ vectors[:, 0].T
        same = np.eye(len(test), dtype=bool)
        combined.append(baseline.Trials(scores[same], scores[~same]))
    return {"paired": _rates(reference), "joint": _rates(combined)}


def report() -> dict[str, object]:
    """Repeated folds reuse the same 32 people. Persist no fitted parameters or scores."""
    opened, closed = joint.development_features()
    repeats = [compare(opened, closed, folds) for folds in partitions()]
    means = {
        method: {
            rate: round(float(np.mean([part[method][rate] for part in repeats])), 6)
            for rate in repeats[0][method]
        }
        for method in repeats[0]
    }
    return {
        "mode": "replay",
        "scope": "Development only, participants 01–32. Descriptive pooled ROC points.",
        "dataset": "OpenNeuro ds004148",
        "seconds_per_condition": 60,
        "target_far": baseline.FAR_TARGET,
        "seed": SEED,
        "repeats": REPEATS,
        "genuine_per_partition": 32,
        "impostor_per_partition": 224,
        "means": means,
        "tar_by_partition": {
            method: [part[method]["tar"] for part in repeats] for method in means
        },
    }


if __name__ == "__main__":
    print(json.dumps(report(), allow_nan=False, indent=2))
