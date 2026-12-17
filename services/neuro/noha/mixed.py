"""One joint, multitaper and Hann embedding with fixed cosine weights."""

from dataclasses import dataclass

import numpy as np

from ml.train.phase import PhaseEncoder

from .coherence import Branch, features
from .encoder import Matrix, normalize
from .joint import DIMENSIONS as JOINT_WIDTH

CUTOFF = 0.9068587397714426
DIMENSIONS = JOINT_WIDTH + 4 * 72 + 2 * 240 + 2 * 144
_SHAPE_END = JOINT_WIDTH + 2 * 240


@dataclass(frozen=True, repr=False)
class MixedEncoder:
    high_resolution: PhaseEncoder
    coherence: Branch
    lag: Branch

    def embed(self, paired: Matrix) -> Matrix:
        hann = self.high_resolution.embed(paired)
        _, coherence, lag = features(paired)
        parts = [np.sqrt(0.5) * normalize(hann[:JOINT_WIDTH])]
        for branch, values, weight in (
            (self.coherence, coherence, 0.20),
            (self.lag, lag, 0.10),
        ):
            opened, closed = values
            combined = branch[0].project(0.4 * opened + 0.6 * closed)
            for view in (combined, branch[1].project(closed)):
                parts.append(np.sqrt(weight / 2) * normalize(view.mean(axis=0)))
        for chunk in (hann[JOINT_WIDTH:_SHAPE_END], hann[_SHAPE_END:]):
            parts.append(np.sqrt(0.1) * normalize(chunk))
        return np.concatenate(parts)
