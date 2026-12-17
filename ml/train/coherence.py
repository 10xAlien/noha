"""Fit the multitaper encoder on the development split of OpenNeuro ds004148."""

from dataclasses import dataclass

import numpy as np
from noha.coherence import Branch, CoherenceEncoder, features
from noha.encoder import Matrix
from noha.longitudinal import Projection

from ml.eval.visits import TRAIN
from ml.train import joint, longitudinal


def _fit(x: Matrix) -> Projection:
    median = np.median(x, axis=(0, 1, 2))
    scale = 1.4826 * np.median(np.abs(x - median), axis=(0, 1, 2)) + 1e-8
    z = np.clip((x - median) / scale, -3, 3)
    center = z.mean(axis=(0, 1, 2))
    z -= center
    visits = z.mean(axis=2)
    across = visits.mean(axis=1)
    width = z.shape[-1]
    residual = (z - across[:, None, None, :]).reshape(-1, width)
    rows = np.vstack(
        [residual / np.sqrt(30), visits[:, 1] - visits[:, 0], np.sqrt(0.5) * across]
    )
    values, axes = np.linalg.eigh(rows.T @ rows / len(x) + 0.5 * np.eye(width))
    return Projection(median, scale, center, (axes / np.sqrt(values)) @ axes.T)


@dataclass(frozen=True, repr=False)
class Development:
    opened: Matrix
    closed: Matrix
    shape: Matrix
    coherence: Matrix
    lag: Matrix

    def fit(self, rows: slice | np.ndarray) -> CoherenceEncoder:
        def branch(x: Matrix) -> Branch:
            opened, closed = x[rows, :, 0], x[rows, :, 1]
            return _fit(0.4 * opened + 0.6 * closed), _fit(closed)

        return CoherenceEncoder(
            joint.fit(self.opened[rows], self.closed[rows]),
            branch(self.shape),
            branch(self.coherence),
            branch(self.lag),
        )


def extract(data: Matrix) -> Development:
    if data.shape[1:] != (2, 2, 4, 9600):
        raise ValueError("Expected two complete paired visits per development participant")
    rows = [features(pair) for person in data for pair in person]

    def stack(branch: int) -> Matrix:
        return np.stack([x[branch] for x in rows]).reshape(len(data), 2, 2, 15, -1)

    return Development(
        longitudinal.extract(data[:, :, 0], "open"),
        longitudinal.extract(data[:, :, 1], "closed"),
        stack(0),
        stack(1),
        stack(2),
    )


def development() -> Development:
    if TRAIN != range(1, 33):
        raise ValueError("Unexpected training partition")
    return extract(longitudinal.recordings(TRAIN, "both"))


def train() -> CoherenceEncoder:
    return development().fit(slice(None))
