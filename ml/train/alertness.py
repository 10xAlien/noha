"""Fit a regularized wake gate, calibrate refusals and evaluate on disjoint people."""

import argparse
import json
from collections.abc import Iterable
from hashlib import sha256

import numpy as np
from noha.alertness import FEATURES, HIDDEN, LABELS, MODEL, WakeModel, features
from scipy.optimize import minimize
from scipy.special import log_softmax

from data.sleep_cassette import MANIFEST, RATE, load

REPORT = MODEL.parents[1] / "metrics" / MODEL.name


type Group = tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]


def examples(ids: Iterable[int]) -> Group:
    vectors, targets, people, adjacent = [], [], [], []
    for subject in ids:
        data, labels = load(subject)
        valid = labels >= 0
        x = np.concatenate([features(data[i : i + 64], RATE) for i in range(0, len(data), 64)])
        vectors.append(x[valid])
        targets.append(labels[valid])
        adjacent.append(np.r_[False, valid[1:] & valid[:-1]][valid])
        people.append(np.full(valid.sum(), subject, dtype=int))
        print(f"SC4{subject:02d}  {np.bincount(labels[valid]).tolist()}", flush=True)
    return (
        np.concatenate(vectors),
        np.concatenate(targets),
        np.concatenate(people),
        np.concatenate(adjacent),
    )


def fit(
    x: np.ndarray, y: np.ndarray, *, seed: int = 0, wearable: bool = False
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    mean = x.mean(axis=0)
    scale = x.std(axis=0)
    x = (x - mean) / scale
    if wearable:
        x = np.clip(x, -4, 4)
    x = np.column_stack((x, np.ones(len(x))))
    # Each label contributes equally, including short transitions through stage 1.
    weights = 1 / np.bincount(y)[y, None] / 3
    desired = np.eye(3)[y]

    count = HIDDEN * (FEATURES + 1)
    regularizer = 0.0006

    def unpack(flat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return flat[:count].reshape(-1, HIDDEN), flat[count:].reshape(HIDDEN, 3)

    def objective(flat: np.ndarray) -> tuple[float, np.ndarray]:
        w, u = unpack(flat)
        hidden = np.tanh(x @ w)
        log_p = log_softmax(hidden @ u, axis=1)
        loss = -(desired * log_p * weights).sum() + regularizer * (flat @ flat) / 2
        grad = (np.exp(log_p) - desired) * weights
        first = x.T @ ((grad @ u.T) * (1 - hidden * hidden))
        second = hidden.T @ grad
        return float(loss), np.r_[first.ravel(), second.ravel()] + regularizer * flat

    # Freeze each optimization budget before calibration.
    limit = 160 if wearable else 200
    initial = np.random.default_rng(seed).normal(scale=0.1, size=count + HIDDEN * 3)
    result = minimize(
        objective, initial, method="L-BFGS-B", jac=True, options={"maxiter": limit}
    )
    if not result.success and result.nit != limit:
        raise ValueError(result.message)
    return mean, scale, *unpack(result.x)


def evaluate(model: WakeModel, group: Group, *, clean: np.ndarray | None = None) -> dict:
    x, y, people, adjacent = group
    guesses = np.array([LABELS.index(label) for label in model.predict(x)])
    if clean is not None:
        guesses[~clean] = LABELS.index("unknown")
    confusion = np.zeros((3, 4), dtype=int)
    np.add.at(confusion, (y, guesses), 1)
    gate = adjacent & (guesses == 0) & (np.roll(guesses, 1) == 0)
    return {
        "gate_wake_accepted": int(np.sum(gate & (y == 0))),
        "gate_nonwake_accepted": int(np.sum(gate & (y != 0))),
        "gate_subjects_with_wake_accepted": len(np.unique(people[gate & (y == 0)])),
        "subjects": np.unique(people).tolist(),
        "confusion": confusion.tolist(),
        "wake_accepted": int(confusion[0, 0]),
        "wake_total": int(confusion[0].sum()),
        "nonwake_accepted": int(confusion[1:, 0].sum()),
        "nonwake_total": int(confusion[1:].sum()),
        "subjects_with_wake_accepted": len(np.unique(people[(y == 0) & (guesses == 0)])),
    }


def train_model(train: Group, calibration: Group) -> None:

    mean, scale, hidden, beta = fit(train[0], train[1])
    # Require more evidence than every in-distribution non-wake training or calibration row.
    nonwake = np.concatenate([x[y != 0] for x, y, _, _ in (train, calibration)])
    z = (nonwake - mean) / scale
    z = z[np.max(np.abs(z), axis=1) <= 6]
    scores = np.tanh(z @ hidden[:-1] + hidden[-1]) @ beta
    margin = scores[:, 0] - np.logaddexp(scores[:, 1], scores[:, 2])
    parameters = {
        "version": "noha-alertness-v1",
        "mean": mean.tolist(),
        "scale": scale.tolist(),
        "hidden": hidden.tolist(),
        "coefficients": beta.tolist(),
        "margin": max(4.0, float(margin.max()) + 0.5),
    }
    MODEL.write_text(json.dumps(parameters, allow_nan=False, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fit", action="store_true", help="Refit and replace the bundled model"
    )
    args = parser.parse_args()
    train = examples([*range(8), *range(16, 24)])
    calibration = examples(range(8, 16))
    if args.fit:
        train_model(train, calibration)
    model = WakeModel.load(MODEL)
    report = {
        "manifest_sha256": sha256(MANIFEST.read_bytes()).hexdigest(),
        "model_sha256": sha256(MODEL.read_bytes()).hexdigest(),
        "true_rows": LABELS[:3],
        "predicted_columns": LABELS,
        "train": evaluate(model, train),
        "calibration": evaluate(model, calibration),
        "evaluation": evaluate(model, examples([24, 25, 30, 31, 32, 40, 41, 42])),
        "confirmation": evaluate(model, examples([43, 44, 50, 51, 53, 60, 61, 62])),
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(report["evaluation"])
    print(report["confirmation"])


if __name__ == "__main__":
    main()
