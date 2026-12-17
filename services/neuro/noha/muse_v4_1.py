"""One-date Muse calibration with separate spatial and spectral consistency checks."""

from dataclasses import dataclass
from functools import cache

import numpy as np

from data import muse_single

from . import muse_v4
from .encoder import Matrix, normalize
from .muse import Views, features
from .muse_consensus import _cosine, _filter, _vector  # pyright: ignore[reportPrivateUsage]
from .muse_v4 import _phase  # pyright: ignore[reportPrivateUsage]

MIN_CLEAN = muse_single.MIN_CLEAN
CUTOFF = 1.90
_DIAGONAL = [0, 4, 7, 9]


def _rms(values: Matrix) -> float:
    return float(np.sqrt(np.mean(values**2)))


@dataclass(frozen=True, repr=False)
class OneDayMuse:
    calibration: muse_v4.OneDayMuse
    spatial: Matrix
    upper: Matrix

    @classmethod
    def fit(cls, readings: list[tuple[Matrix, Matrix]]) -> "OneDayMuse":
        """Learn only from the two disjoint readings on the date of enrollment."""
        fit = muse_v4.OneDayMuse.fit(readings)
        blocks = [features(np.concatenate(pair)) for pair in readings]
        rows = tuple(np.stack(x) for x in zip(*blocks, strict=True))
        _, fields = _filter(rows, fit.center, fit.scale, fit.weights)
        return cls(fit, fields[0], normalize(fields[1][:, :10]))

    def _check(
        self, z: Matrix, blocks: Views, fields: Views, x: Matrix, response: Matrix, count: int
    ) -> None:
        fit = self.calibration
        noise = np.sqrt(0.4 + 32 / count)
        residual = z - (z @ fit.basis.T) @ fit.basis
        error = _rms(residual) / noise
        # Demand separation between the two strongest anonymous responses.
        # This check never supplies a participant index to the vault.
        runner_up, peak = np.partition(response, -2)[-2:]
        best = int(response.argmax())
        phase = np.clip((_phase(blocks) - fit.phase_center) / fit.phase_scale, -3, 3)
        lag = _cosine(phase, response @ fit.phase_directions)
        spread = _rms(z[_DIAGONAL]) / noise
        # View 1 is the 15–39 Hz spatial log spectrum. Its first ten
        # coefficients describe the frequency average of the upper triangle.
        magnitude = _rms(fields[1][_DIAGONAL]) / noise
        support = 0.5 * (magnitude + _rms(fields[1]) / noise) + 0.18 * lag + 0.15 * spread
        # Check the match in the full-band spatial view as well as the
        # combined embedding. A concentrated response alone cannot authorize.
        alignment = float(x @ fit.directions[best])
        upper = _cosine(fields[1][:10], response @ self.upper)
        distance = _rms(fields[0] - self.spatial[best])
        evidence = alignment + 0.2 * upper - 0.6 * distance
        # Require a joint margin. Shorter readings need stronger evidence
        # because they estimate each band from fewer independent epochs.
        margin = 1.15 + 0.2 * max(0.0, np.sqrt(48 / count) - 1)
        if not (
            error <= 1.25
            and peak - runner_up >= 0.11
            and support >= 0.63
            and evidence >= 0.04
            and support + 2 * evidence >= margin
        ):
            raise ValueError("Outside Muse signal support")

    def _encode_blocks(self, blocks: Views, count: int, *, check: bool = True) -> Matrix:
        if count < MIN_CLEAN:
            raise ValueError("Insufficient clean Muse EEG")
        fit = self.calibration
        z, fields = _filter(blocks, fit.center, fit.scale, fit.weights)
        x = _vector(fields)
        response = x @ fit.analysis
        if check:
            self._check(z, blocks, fields, x, response, count)
        # Preserve a continuous response across all directions plus the probe.
        return normalize((response * np.abs(response) ** 1.5) @ fit.directions + 0.035 * x)

    def _encode(self, volts: Matrix, *, check: bool) -> Matrix:
        if len(volts) < MIN_CLEAN:
            raise ValueError("Insufficient clean Muse EEG")
        return self._encode_blocks(features(volts), len(volts), check=check)

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return np.stack([self._encode(x, check=False) for x in reads])

    def probe(self, volts: Matrix) -> Matrix:
        return self._encode(volts, check=True)


@cache
def public_model() -> OneDayMuse:
    return OneDayMuse.fit([muse_single.load(i, 2) for i in range(1, 13)])
