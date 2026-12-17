"""Learn 14 shared cosine weights from cross-fitted mixed-v1 directions."""

import json
from typing import Protocol, cast

import numpy as np
from noha.encoder import Matrix
from noha.margin import WEIGHTS, directions
from scipy.optimize import minimize  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

from ml.eval import joint
from ml.eval.coherence import combine
from ml.eval.visits import TRAIN
from ml.train import coherence, longitudinal, phase

# Mixed-v1 weights, decomposed by spatial/temporal and eye-condition views.
PRIOR = np.array(
    [0.5 * 0.75 * w for w in (0.5, 0.2, 0.3)]
    + [0.5 * 0.25 * w for w in (0.5, 0.2, 0.3)]
    + [0.1, 0.1, 0.05, 0.05, 0.04, 0.06, 0.04, 0.06]
)
FLOOR = 0.38
PENALTY = 0.5
LOWER = 0.15
UPPER = 0.002


class _Solution(Protocol):
    success: bool
    x: Matrix


def development() -> Matrix:
    """Refit every transform on 24 people before scoring the remaining eight."""
    if TRAIN != range(1, 33):
        raise ValueError("Unexpected development participants")
    raw = longitudinal.recordings(TRAIN, "both")
    tapers = coherence.extract(raw)
    hann = phase.extract(raw)
    blocks: list[Matrix] = []
    for partition in joint.partitions():
        for test in partition:
            fit = np.delete(np.arange(len(TRAIN)), test)
            model = tapers.fit(fit)
            base = model.base.pool(tapers.opened[test], tapers.closed[test])
            current = model.pool(
                base,
                (
                    tapers.shape[test].transpose(2, 0, 1, 3, 4),
                    tapers.coherence[test].transpose(2, 0, 1, 3, 4),
                    tapers.lag[test].transpose(2, 0, 1, 3, 4),
                ),
            )
            reference = hann.fit(fit)
            original = np.stack(
                [
                    reference.pool(hann.paired[i, v], hann.shape[i, v], hann.phase[i, v])
                    for i in test
                    for v in (0, 1)
                ]
            ).reshape(len(test), 2, -1)
            blocks.append(combine(original, current, mixed=True))
    pooled = np.stack(blocks).reshape(joint.REPEATS, 4, 8, 2, -1)
    return np.stack(
        [np.einsum("fqid,fqjd->fqij", v[:, :, :, 0], v[:, :, :, 1]) for v in directions(pooled)]
    )


def fit(scores: Matrix) -> Matrix:
    """Minimize the gap between the worst two tails with simplex-constrained weights."""
    if (
        scores.shape != (len(PRIOR), joint.REPEATS, 4, 8, 8)
        or not np.isfinite(scores).all()
        or np.any(np.abs(scores) > 1 + 1e-12)
    ):
        raise ValueError("Expected finite pairwise cosines for all development folds")
    same = np.eye(8, dtype=bool)
    genuine = scores[..., same].reshape(len(PRIOR), -1).T
    different = scores[..., ~same].reshape(len(PRIOR), -1).T
    count_low = int(len(genuine) * LOWER)
    count_high = int(len(different) * UPPER)

    def objective(weights: Matrix) -> tuple[float, Matrix]:
        low = np.argpartition(genuine @ weights, count_low)[:count_low]
        high = np.argpartition(-(different @ weights), count_high)[:count_high]
        positive = genuine[low].mean(axis=0)
        negative = different[high].mean(axis=0)
        upper = float(negative @ weights)
        delta = weights - PRIOR
        loss = max(upper, FLOOR) - positive @ weights + PENALTY * np.sum(delta**2)
        gradient = (negative if upper > FLOOR else 0) - positive + 2 * PENALTY * delta
        return float(loss), gradient

    def simplex(weights: Matrix) -> float:
        return float(weights.sum() - 1)

    result = cast(
        _Solution,
        minimize(
            objective,
            PRIOR,
            jac=True,
            method="SLSQP",
            bounds=[(0, 1)] * len(PRIOR),
            constraints={"type": "eq", "fun": simplex},
            options={"ftol": 1e-8, "maxiter": 150},
        ),
    )
    fitted = result.x
    if (
        not result.success
        or not np.isfinite(fitted).all()
        or np.any(fitted < 0)
        or not np.isclose(fitted.sum(), 1)
    ):
        raise ValueError("No valid solution for the margin weights")
    return fitted


if __name__ == "__main__":
    weights = fit(development())
    print(
        json.dumps(
            {
                "training_subjects": len(TRAIN),
                "partitions": joint.REPEATS,
                "seed": joint.SEED,
                "weights": weights.tolist(),
                "maximum_difference_from_frozen": float(np.max(np.abs(weights - WEIGHTS))),
            },
            indent=2,
            allow_nan=False,
        )
    )
