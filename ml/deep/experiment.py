"""Optional, offline EEGNet metric learner. Only aggregate results persist."""

import json
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import torch
from braindecode.models import EEGNet
from noha.encoder import DURATIONS, Matrix
from scipy import signal
from torch import Tensor, nn
from torch.nn import functional as F

from ml.eval import baseline
from ml.eval.metric import BOOTSTRAPS, summarize
from ml.train.metric import CALIBRATION, HELD_OUT, TRAIN, cohort

OUTPUT = Path(__file__).with_name("report.json")
SEED = 1729
EPOCHS = 24
DIMENSIONS = 16
TEMPERATURE = 0.1
PEOPLE = 16
PER_RUN = 3
BATCH = PEOPLE * 2 * PER_RUN
CHANNELS = len(baseline.CHANNELS)
FILTER = signal.butter(4, (1, 40), fs=baseline.SAMPLE_RATE, btype="bandpass", output="sos")


def windows(samples: Matrix) -> Matrix:
    """Filter each four-second window independently. No neighboring probes contribute."""
    if (
        samples.shape != (CHANNELS, baseline.WINDOW_COUNT * baseline.WINDOW)
        or not np.isfinite(samples).all()
    ):
        raise ValueError("Expected 60 seconds of finite four-channel data")
    x = samples.reshape(CHANNELS, baseline.WINDOW_COUNT, baseline.WINDOW).swapaxes(0, 1)
    return signal.sosfiltfilt(FILTER, x * 1e6, axis=-1)


def standardize(x: Matrix, scale: float) -> Tensor:
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Expected a positive finite training RMS")
    return torch.from_numpy(np.clip(x / scale, -6, 6).astype(np.float32))


def batches(x: Tensor, rng: np.random.Generator) -> Iterator[tuple[Tensor, Tensor]]:
    """Visit every training window once. Pair three windows per run per person."""
    count, runs, length = x.shape[:3]
    if runs != 2 or length % PER_RUN or count % PEOPLE:
        raise ValueError("Expected complete pairs and balanced batches")
    order = rng.random((count, runs, length)).argsort(axis=-1)
    shuffled = x[torch.arange(count)[:, None, None], torch.arange(runs)[None, :, None], order]
    for offset in range(0, length, PER_RUN):
        for group in rng.permutation(count).reshape(-1, PEOPLE):
            block = shuffled[group, :, offset : offset + PER_RUN]
            yield block.flatten(0, 2), torch.from_numpy(group).repeat_interleave(2 * PER_RUN)


def contrastive(output: Tensor, labels: Tensor) -> Tensor:
    """Mean negative log probability over all non-self, same-person positives."""
    z = F.normalize(output, dim=1)
    diagonal = torch.eye(len(z), dtype=torch.bool)
    positives = (labels[:, None] == labels[None, :]) & ~diagonal
    if not positives.any(dim=1).all():
        raise ValueError("Every anchor needs at least one positive")
    logits = (z @ z.T / TEMPERATURE).masked_fill(diagonal, -torch.inf)
    losses = -F.log_softmax(logits, dim=1).masked_fill(~positives, 0)
    return (losses.sum(dim=1) / positives.sum(dim=1)).mean()


def network() -> nn.Module:
    return EEGNet(
        n_chans=CHANNELS,
        n_outputs=DIMENSIONS,
        n_times=baseline.WINDOW,
        drop_prob=0.1,
        batch_norm_momentum=0.1,
    )


def fit(x: Tensor) -> tuple[nn.Module, list[float]]:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    model = network().train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=0.01)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)
    history = []
    for epoch in range(EPOCHS):
        values = []
        for batch, labels in batches(x, rng):
            optimizer.zero_grad(set_to_none=True)
            loss = contrastive(model(batch), labels)
            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss")
            loss.backward()
            optimizer.step()
            values.append(loss.item())
        schedule.step()
        history.append(round(float(np.mean(values)), 6))
        print(
            f"Epoch {epoch + 1}/{EPOCHS}, mean supervised contrastive loss {history[-1]}",
            flush=True,
        )
    return model.eval(), history


@torch.inference_mode()
def embed(model: nn.Module, x: Tensor) -> Matrix:
    """Freeze batch-normalization and dropout throughout calibration and evaluation."""
    if model.training:
        raise ValueError("Expected a frozen evaluation model")
    encoded = torch.cat([model(batch) for batch in x.flatten(0, 2).split(BATCH)])
    return encoded.double().numpy().reshape(*x.shape[:3], DIMENSIONS)


def report() -> dict[str, object]:
    partitions = (range(1, 15), TRAIN, CALIBRATION, HELD_OUT)
    if len(set().union(*partitions)) != sum(map(len, partitions)):
        raise ValueError("Overlapping subject partitions")
    train = cohort(TRAIN, windows)
    scale = float(np.sqrt(np.mean(train**2)))
    model, history = fit(standardize(train, scale))
    validation = embed(model, standardize(cohort(CALIBRATION, windows), scale))
    thresholds = {s: baseline.trials(validation, s // 4).cutoff() for s in DURATIONS}
    test = embed(model, standardize(cohort(HELD_OUT, windows), scale))
    count = len(HELD_OUT)
    draws = np.random.default_rng(0).integers(count, size=(BOOTSTRAPS, count))
    measurements = {}
    for seconds, cutoff in thresholds.items():
        scores = baseline.trials(test, seconds // 4)
        for key, value in summarize(scores, cutoff, draws).items():
            measurements[f"eegnet_{seconds}s_{key}"] = value
    return {
        "mode": "replay",
        "model": "Braindecode EEGNet, supervised contrastive loss",
        "dataset": "PhysioNet EEGMMIDB 1.0.0",
        "scope": "Same visit, eyes open to eyes closed. Retrospective model comparison.",
        "seed": SEED,
        "epochs": EPOCHS,
        "batch_size": BATCH,
        "parameters": sum(p.numel() for p in model.parameters()),
        "temperature": TEMPERATURE,
        "epoch_loss": history,
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "held_out_subjects": len(HELD_OUT),
        "calibration_far_target": baseline.FAR_TARGET,
        "bootstrap_probe_samples": BOOTSTRAPS,
        "measurements": measurements,
    }


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(report(), allow_nan=False, indent=2) + "\n")
    print(f"Saved aggregate EEGNet comparison to {OUTPUT.name}")
