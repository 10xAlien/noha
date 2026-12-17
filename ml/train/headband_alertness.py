"""Train the AF7/AF8 wake gate on BOAS human consensus stages."""

import argparse
import json
from hashlib import sha256

import numpy as np
from noha.alertness import LABELS, WEARABLE, WakeModel, features

from data import boas
from ml.train.alertness import Group, evaluate, fit

REPORT = WEARABLE.parents[1] / "metrics" / WEARABLE.name


def quality(data: np.ndarray) -> np.ndarray:
    """Apply the live voltage, variation, flatline and step checks to both frontal channels."""
    sd = data.reshape(-1, 2, 30, 160).std(axis=-1)
    diff = np.abs(np.diff(data, axis=-1))
    flat = np.lib.stride_tricks.sliding_window_view(diff == 0, 16, axis=-1)
    return (
        (np.max(np.abs(data), axis=(1, 2)) < 1e-3)
        & ((sd >= 1e-6) & (sd <= 250e-6)).all(axis=(1, 2))
        & (diff.max(axis=(1, 2)) <= 300e-6)
        & ~flat.all(axis=-1).any(axis=(1, 2))
    )


def examples(ids: tuple[int, ...]) -> tuple[Group, np.ndarray]:
    vectors, targets, people, adjacent, clean = [], [], [], [], []
    for night in ids:
        data, labels = boas.load(night)
        valid = labels >= 0
        x = np.concatenate([features(data[i : i + 64], 160) for i in range(0, len(data), 64)])
        vectors.append(x[valid])
        targets.append(labels[valid])
        people.append(np.full(valid.sum(), night, dtype=int))
        adjacent.append(np.r_[False, valid[1:] & valid[:-1]][valid])
        clean.append(quality(data)[valid])
        print(f"BOAS {night}  {np.bincount(labels[valid]).tolist()}", flush=True)
    return (
        np.concatenate(vectors),
        np.concatenate(targets),
        np.concatenate(people),
        np.concatenate(adjacent),
    ), np.concatenate(clean)


def train_model(train: tuple[Group, np.ndarray], calibration: tuple[Group, np.ndarray]) -> None:
    (x, y, _, _), usable = train
    models = [fit(x[usable], y[usable], seed=seed, wearable=True) for seed in range(3)]
    mean, scale, _, _ = models[0]
    hidden = np.concatenate([p[2] for p in models], axis=1)
    beta = np.concatenate([p[3] for p in models]) / len(models)
    threshold = 4.0
    for (x, y, _, adjacent), clean in (train, calibration):
        z = (x - mean) / scale
        scores = np.tanh(np.clip(z, -4, 4) @ hidden[:-1] + hidden[-1]) @ beta
        margin = scores[:, 0] - np.logaddexp(scores[:, 1], scores[:, 2])
        margin[~clean | (np.max(np.abs(z), axis=1) > 6)] = -np.inf
        # Maximize over pairs ending in technician-scored non-wake, not across recording gaps.
        weak = np.minimum(margin, np.roll(margin, 1))
        threshold = max(threshold, float(weak[adjacent & (y != 0)].max()) + 0.5)
    params = {
        "version": "noha-alertness-headband-v1",
        "mean": mean.tolist(),
        "scale": scale.tolist(),
        "hidden": hidden.tolist(),
        "coefficients": beta.tolist(),
        "margin": threshold,
    }
    WEARABLE.write_text(json.dumps(params, indent=2, allow_nan=False) + "\n")


def sustained_wake(model: WakeModel) -> dict:
    """Test the additional 20 seconds of wake checks on aligned evaluation starts."""
    table = np.zeros((2, 2), dtype=int)
    people = set()
    for night in boas.EVALUATE:
        data, labels = boas.load(night)
        clean = quality(data)
        vectors = np.concatenate(
            [features(data[i : i + 64], 160) for i in range(0, len(data), 64)]
        )
        passing = clean & (labels >= 0) & (np.array(model.predict(vectors)) == "awake")
        for i in np.flatnonzero(passing[1:-1] & passing[:-2] & (labels[2:] >= 0)) + 1:
            # Only consume the first 20 seconds after review. No lookahead at the
            # rest of the next 30-second label or its signal-quality outcome.
            source = np.concatenate(data[i - 1 : i + 2], axis=1)
            windows = np.stack(
                [source[:, offset : offset + 9600] for offset in range(320, 3201, 320)]
            )
            epochs = windows.reshape(10, 2, 2, 4800).transpose(0, 2, 1, 3).reshape(20, 2, 4800)
            if quality(epochs).all() and all(
                label == "awake" for label in model.predict(features(epochs, 160))
            ):
                table[int(labels[i] != 0), int(labels[i + 1] != 0)] += 1
                if labels[i] == labels[i + 1] == 0:
                    people.add(night)
    return {"accepted_start_by_end": table.tolist(), "wake_to_wake_people": len(people)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fit", action="store_true", help="Refit and replace the bundled model"
    )
    args = parser.parse_args()
    boas.check_split()
    train, calibration = examples(boas.TRAIN), examples(boas.CALIBRATE)
    if args.fit:
        train_model(train, calibration)
    model = WakeModel.load()
    report = {
        "manifest_sha256": sha256(boas.MANIFEST.read_bytes()).hexdigest(),
        "model_sha256": sha256(WEARABLE.read_bytes()).hexdigest(),
        "true_rows": LABELS[:3],
        "predicted_columns": LABELS,
    }
    for name, (group, clean) in zip(
        ("train", "calibration", "evaluation"),
        (train, calibration, examples(boas.EVALUATE)),
        strict=True,
    ):
        report[name] = {
            **evaluate(model, group, clean=clean),
            "quality_refused": int((~clean).sum()),
        }
        print(name, report[name], flush=True)
    report["sustained"] = sustained_wake(model)
    REPORT.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
