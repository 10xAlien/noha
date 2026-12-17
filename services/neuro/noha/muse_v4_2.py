"""Single-day Muse profile with independent spectral and spatial consistency checks."""

from dataclasses import dataclass
from functools import cache

import numpy as np

from data import muse_single

from . import muse_v4
from .encoder import Matrix, normalize
from .muse import Views, features
from .muse_consensus import _cosine, _filter, _ridge, _vector  # pyright: ignore[reportPrivateUsage]
from .muse_v4 import _phase  # pyright: ignore[reportPrivateUsage]

MIN_CLEAN = muse_single.MIN_CLEAN
CUTOFF = 1.95
_DIAGONAL = [0, 4, 7, 9]


def _rms(values: Matrix) -> float:
    return float(np.sqrt(np.mean(values**2)))


def _structure(fields: Views) -> Matrix:
    """Keep three smooth coefficients of log power, inverse coherence and phase."""
    parts = [fields[i].reshape(*fields[i].shape[:-1], 12, -1)[..., :3, :] for i in (0, 2, 4)]
    return normalize(np.concatenate(parts, axis=-1).reshape(*fields[0].shape[:-1], -1))


def _joint(signal: Matrix, structure: Matrix) -> Matrix:
    # In the resulting inner product each scale contributes its squared weight.
    return np.concatenate((np.sqrt(0.75) * signal, 0.5 * structure), axis=-1)


@dataclass(frozen=True, repr=False)
class OneDayMuse:
    calibration: muse_v4.OneDayMuse
    structure: Matrix
    joint_map: Matrix
    spatial: Matrix
    beta: Matrix
    phase: Matrix
    upper: Matrix
    broad: Matrix
    spatial_map: Matrix
    beta_map: Matrix
    detail_map: Matrix
    high_detail_map: Matrix
    first_phase: Matrix
    second_phase: Matrix

    @classmethod
    def fit(cls, readings: list[tuple[Matrix, Matrix]]) -> "OneDayMuse":
        fit = muse_v4.OneDayMuse.fit(readings)
        blocks = [features(np.concatenate(pair)) for pair in readings]
        rows = tuple(np.stack(x) for x in zip(*blocks, strict=True))
        _, fields = _filter(rows, fit.center, fit.scale, fit.weights)

        def phase(volts: Matrix) -> Matrix:
            # Fit two directions per anonymous enrollment row. Both reflect
            # the broad phase profile, independently of finer spectral bins.
            raw = features(volts)[4][:12]
            scaled = (raw - fit.center[4][:12]) / fit.scale[4][:12]
            return normalize(np.clip(scaled, -3, 3) * fit.weights[4][:12])

        structure = _structure(fields)
        return cls(
            fit,
            structure,
            _ridge(_joint(fit.directions, structure), 0.15, 1.4),
            fields[0],
            fields[1],
            fields[4],
            normalize(fields[1][:, :10]),
            _vector(fields, slice(2)),
            _ridge(normalize(fields[0]), 0.1),
            _ridge(normalize(fields[1]), 0.1),
            _ridge(normalize(fields[0][:, 30:]), 0.1),
            _ridge(normalize(fields[1][:, 30:]), 0.1),
            np.stack([phase(a) for a, _ in readings]),
            np.stack([phase(b) for _, b in readings]),
        )

    def _check(
        self,
        z: Matrix,
        blocks: Views,
        fields: Views,
        x: Matrix,
        structure: Matrix,
        joint: Matrix,
        count: int,
    ) -> None:
        fit = self.calibration
        noise = np.sqrt(0.4 + 32 / count)
        residual = z - (z @ fit.basis.T) @ fit.basis
        error = _rms(residual) / noise
        # Both resolutions must identify the same strongest response. Only
        # continuous EEG embeddings leave the model, never an identity or key.
        response = x @ fit.analysis
        runner_up, peak = np.partition(joint, -2)[-2:]
        best = int(joint.argmax())
        if not (best == response.argmax() and peak - runner_up >= 0.05):
            raise ValueError("Outside Muse signal support")
        phase = np.clip((_phase(blocks) - fit.phase_center) / fit.phase_scale, -3, 3)
        lag = _cosine(phase, response @ fit.phase_directions)
        spread = _rms(z[_DIAGONAL]) / noise
        magnitude = _rms(fields[1][_DIAGONAL]) / noise
        support = 0.5 * (magnitude + _rms(fields[1]) / noise) + 0.18 * lag + 0.15 * spread
        alignment = float(x @ fit.directions[best])
        upper = _cosine(fields[1][:10], response @ self.upper)
        distance = _rms(fields[0] - self.spatial[best])
        evidence = alignment + 0.2 * upper - 0.6 * distance
        if not error <= 1.30:
            raise ValueError("Outside Muse signal support")

        # Require broad phase agreement between both halves of enrollment
        # and corroboration by the weaker of the two probe alignments.
        first, second = self.first_phase[best], self.second_phase[best]
        phase_probe = normalize(fields[4][:12])
        repeatability = float(first @ second)
        minimum_match = min(float(phase_probe @ first), float(phase_probe @ second))
        if not repeatability + 0.30 * minimum_match >= 0.72:
            raise ValueError("Outside Muse signal support")

        # In high-energy signals, compare the nine remaining coefficients
        # separately in both bands. Each response must reconstruct the
        # observed spectrum and agree across scales.
        if support >= 1.25:
            fine = fields[0][30:]
            fine_response = normalize(fine) @ self.detail_map
            high_response = normalize(fields[1][30:]) @ self.high_detail_map
            shape = _cosine(fine_response, joint)
            full_error = _rms(fine - joint @ self.spatial[:, 30:])
            beta_error = _rms(fields[1][30:] - joint @ self.beta[:, 30:])
            if (
                shape >= 0.70
                and _cosine(fine_response, high_response) >= 0.50
                and shape - full_error - beta_error >= -0.45
            ):
                return
        if not (
            peak - runner_up >= 0.06
            and structure @ self.structure[best] >= 0.40
            and support >= 0.55
            and evidence >= 0.015
        ):
            raise ValueError("Outside Muse signal support")
        # Require independent spatial and high-band support for the joint response.
        spatial = _cosine(fields[0] @ self.spatial_map, response)
        beta = _cosine(fields[1] @ self.beta_map, response)
        phase_error = _rms(fields[4] - self.phase[best])
        beta_error = _rms(fields[1] - response @ self.beta) / noise
        consistency = spatial + 0.5 * evidence - 0.35 * phase_error - 0.5 * beta_error
        # A dominant broad-band match must also have strong high-band structure.
        broad = self.broad @ _vector(fields, slice(2))
        others = np.arange(len(broad)) != best
        dominance = max(0.0, float(broad[best] - broad[others].max()))
        corroboration = support + 0.6 * beta - dominance
        penalty = 0.1 * max(0.0, np.sqrt(48 / count) - 1)
        if not (consistency >= 0.30 + penalty and corroboration >= 0.65 + penalty):
            raise ValueError("Outside Muse signal support")

    def _encode_blocks(self, blocks: Views, count: int, *, check: bool = True) -> Matrix:
        if count < MIN_CLEAN:
            raise ValueError("Insufficient clean Muse EEG")
        fit = self.calibration
        z, fields = _filter(blocks, fit.center, fit.scale, fit.weights)
        x = _vector(fields)
        structure = _structure(fields)
        joint = _joint(x, structure) @ self.joint_map
        if check:
            self._check(z, blocks, fields, x, structure, joint, count)
        # Anticorrelated directions do not contribute positive evidence.
        return normalize(np.maximum(joint, 0) ** 2.5 @ fit.directions + 0.1**2.5 * x)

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
