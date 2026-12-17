"""Three disjoint EEG blocks must support one coherent paired-date response."""

from dataclasses import dataclass
from functools import cache

import numpy as np

from . import muse_consensus
from .encoder import Matrix, normalize
from .muse import MIN_CLEAN, features
from .muse_consensus import _filter, _vector  # pyright: ignore[reportPrivateUsage]

CUTOFF = 1.80
BLOCKS = 3
MIN_PROBE = BLOCKS * MIN_CLEAN


def supported(direction: Matrix, response: Matrix) -> bool:
    """A positive projection must carry four times the mean residual energy per axis."""
    strength = float(response @ direction)
    residual = response - strength * direction
    return strength > 0 and strength**2 * (len(direction) - 1) >= 4 * float(residual @ residual)


@dataclass(frozen=True, repr=False)
class QuorumMuse:
    paired: muse_consensus.ConsensusMuse

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return self.paired.enroll(reads)

    def probe(self, volts: Matrix) -> Matrix:
        if len(volts) < MIN_PROBE:
            raise ValueError("Insufficient clean Muse EEG")
        whole = self.paired.probe(volts)
        # Project the accepted whole reading back to the paired reference directions.
        direction = normalize(whole @ self.paired.analysis)
        votes = 0
        for block in np.array_split(volts, BLOCKS):
            _, fields = _filter(
                features(block), self.paired.center, self.paired.scale, self.paired.reliability
            )
            response = _vector(fields) @ self.paired.analysis
            votes += int(supported(direction, response))
        if votes < 2:
            raise ValueError("Inconsistent Muse signal")
        return whole


@cache
def public_model() -> QuorumMuse:
    return QuorumMuse(muse_consensus.public_model())
