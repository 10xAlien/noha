"""Fit additional spectral shape and phase features on development participants only."""

from dataclasses import dataclass
from typing import cast

import numpy as np
from noha.encoder import WINDOW, Matrix, normalize
from noha.joint import JointEncoder
from noha.longitudinal import Projection, features
from scipy.fft import dct  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

from ml.eval.visits import TRAIN
from ml.train import joint, longitudinal

PAIR = np.triu_indices(4, k=1)
FRAME = WINDOW // 2
TAPER = np.hanning(FRAME)
type Pair = tuple[Matrix, Matrix]


def spectra(pair: Matrix) -> Pair:
    """Measure shape and imaginary coherency entirely inside individual 4 s epochs."""
    if (
        pair.ndim != 3
        or pair.shape[:2] != (2, 4)
        or not pair.shape[-1]
        or pair.shape[-1] % WINDOW
        or not np.isfinite(pair).all()
        or np.max(np.abs(pair)) > 1
    ):
        raise ValueError("Expected paired four-channel epochs in volts")
    epochs = pair.reshape(2, 4, -1, WINDOW).swapaxes(1, 2)
    frames = np.lib.stride_tricks.sliding_window_view(epochs, FRAME, axis=-1)[
        ..., :: FRAME // 4, :
    ]
    centered = frames - frames.mean(axis=-1, keepdims=True)
    # 3 to below 39 Hz at 0.5 Hz resolution. Each block contains five local frames.
    coeff = np.fft.rfft(centered * TAPER, axis=-1)[..., 6:78]
    a, b = PAIR
    extended = np.concatenate((coeff, coeff[:, :, a] - coeff[:, :, b]), axis=2)
    power = (np.abs(extended) ** 2).mean(axis=-2)
    if not np.isfinite(power).all() or np.any(power <= 0):
        raise ValueError("Missing spectral variation")
    shape = cast(Matrix, dct(np.log(power), type=2, norm="ortho", axis=-1))[..., 2:26]
    cross = (coeff[:, :, a] * coeff[:, :, b].conj()).mean(axis=-2)
    imaginary = cross.imag / np.sqrt(power[:, :, a] * power[:, :, b])
    phase = imaginary.reshape(*imaginary.shape[:-1], 24, 3).mean(axis=-1)
    return shape.reshape(2, len(epochs[0]), 240), phase.reshape(2, len(epochs[0]), 144)


def branch(x: Matrix) -> Projection:
    """Downweight features that drift between visits, keeping a ridge of two."""
    if x.ndim != 4 or len(x) < 2 or x.shape[1:3] != (2, 15) or not np.isfinite(x).all():
        raise ValueError("Expected complete pairs of minute-long development readings")
    median = np.median(x, axis=(0, 1, 2))
    scale = 1.4826 * np.median(np.abs(x - median), axis=(0, 1, 2)) + 1e-8
    z = np.clip((x - median) / scale, -3, 3)
    center = z.mean(axis=(0, 1, 2))
    z -= center
    means = z.mean(axis=2)
    across = means.mean(axis=1)
    residual = z - across[:, None, None, :]
    width = x.shape[-1]
    rows = np.vstack(
        [residual.reshape(-1, width) / np.sqrt(30), means[:, 1] - means[:, 0], 0.7 * across]
    )
    vals, axes = np.linalg.eigh(rows.T @ rows / len(x) + 2 * np.eye(width))
    return Projection(median, scale, center, (axes / np.sqrt(vals)) @ axes.T)


@dataclass(frozen=True, repr=False)
class PhaseEncoder:
    base: JointEncoder
    shape: tuple[Projection, Projection]
    phase: tuple[Projection, Projection]

    def embed(self, paired: Matrix) -> Matrix:
        shape, phase = spectra(paired)
        raw = np.stack([features(paired[0], "open"), features(paired[1], "closed")])
        return self.pool(raw, shape, phase)

    def pool(self, raw: Matrix, shape: Matrix, phase: Matrix) -> Matrix:
        parts = [np.sqrt(0.60) * self.base.pool(raw[0], raw[1])]
        for branch_pair, values in ((self.shape, shape), (self.phase, phase)):
            for p, v, w in zip(branch_pair, values, (0.08, 0.12), strict=True):
                parts.append(np.sqrt(w) * normalize(p.project(v).mean(axis=0)))
        return np.concatenate(parts)


@dataclass(frozen=True, repr=False)
class Development:
    paired: Matrix
    shape: Matrix
    phase: Matrix

    def fit(self, rows: slice | np.ndarray) -> PhaseEncoder:
        def condition(x: Matrix) -> tuple[Projection, Projection]:
            return branch(x[rows, :, 0]), branch(x[rows, :, 1])

        x = self.paired[rows]
        return PhaseEncoder(
            joint.fit(x[:, :, 0], x[:, :, 1]), condition(self.shape), condition(self.phase)
        )


def extract(data: Matrix) -> Development:
    if data.shape[1:] != (2, 2, 4, 15 * WINDOW):
        raise ValueError("Unexpected development dimensions")
    raw: list[Matrix] = []
    shape: list[Matrix] = []
    phase: list[Matrix] = []
    for person in data:
        for pair in person:
            raw.append(np.stack([features(pair[0], "open"), features(pair[1], "closed")]))
            s, p = spectra(pair)
            shape.append(s)
            phase.append(p)

    def stack(rows: list[Matrix]) -> Matrix:
        return np.stack(rows).reshape(len(data), 2, 2, 15, -1)

    return Development(stack(raw), stack(shape), stack(phase))


def train() -> PhaseEncoder:
    if TRAIN != range(1, 33):
        raise ValueError("Unexpected development identities")
    return extract(longitudinal.recordings(TRAIN, "both")).fit(slice(None))
