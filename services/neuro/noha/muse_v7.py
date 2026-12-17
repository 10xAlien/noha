"""Experimental Muse matcher. One enrollment, plus a fixed reference bank. Offline only."""

from dataclasses import dataclass

import numpy as np

from .encoder import Matrix, normalize
from .muse_v6 import MIN_CLEAN, epochs

CUTOFF = 1.98
MIN_SCORE = 0.24
MIN_SUPPORT = 0.37
MIN_LEAD = 0.03
MIN_PHASE_VARIATION = 0.23
_BASIS = np.cos(np.pi / 38 * np.outer(np.arange(18), np.arange(38) + 0.5)) / np.sqrt(19)
_BASIS[0] /= np.sqrt(2)
# Intervals index the real and imaginary components of the log cross spectrum,
# coherence, inverse coherence, differential lag and spatially whitened spectrum.
_FAMILIES = (
    (0, 10, 0.25),
    (22, 28, 0.25 / 3),
    (50, 56, 0.25 / 3),
    (34, 40, 0.25 / 3),
    (10, 16, 0.15 / 2),
    (16, 22, 0.15 / 2),
    (40, 50, 0.15),
)
_BROAD = ((0, 6), (2, 10))
_SLICES = tuple(
    (a, b, start, end, w / (2 * len(bands)), mean)
    for a, b, w in _FAMILIES
    for bands in [_BROAD if a in (0, 16, 40) else _BROAD[:1]]
    for start, end in bands
    for mean in (True, False)
) + tuple(
    (a, b, 6, 18, 0.20 / 8, mean)
    for a, b in ((0, 10), (16, 22), (28, 34), (40, 50))
    for mean in (True, False)
)
_WEIGHTS = np.array([r[4] for r in _SLICES])
type Pair = tuple[Matrix, Matrix]


def describe(volts: Matrix) -> Matrix:
    """One robust spectral summary per reading, always in the native montage."""
    if len(volts) < MIN_CLEAN:
        raise ValueError("Insufficient clean Muse EEG")
    features = np.sort(epochs(volts), axis=0)
    k = int(0.15 * len(features))
    trimmed = features[k:-k]
    return _BASIS @ np.stack([trimmed.mean(0), features[k], features[-1 - k], trimmed.std(0)])


def _parts(row: Matrix) -> tuple[Matrix, ...]:
    if row.shape != (4, 18, 56) or not np.isfinite(row).all():
        raise ValueError("Invalid Muse summary")
    return tuple(
        row[0, lo:hi, a:b].reshape(-1) if mean else row[1:, lo:hi, a:b].reshape(-1)
        for a, b, lo, hi, _, mean in _SLICES
    )


@dataclass(frozen=True, repr=False)
class _View:
    center: Matrix
    scale: Matrix
    rms: float
    references: Matrix

    @classmethod
    def fit(cls, columns: tuple[Matrix, ...]) -> "_View":
        samples = np.stack(columns)
        center = samples.mean(0)
        scale = samples.std(0).clip(1e-6)
        x = ((samples - center) / scale).clip(-3, 3) * scale**0.25
        rms = float(x.std())
        if rms <= 1e-10:
            raise ValueError("Insufficient Muse reference diversity")
        return cls(center, scale, rms, (x[::2] + x[1::2]) * (0.5 / rms))

    def evaluate(self, x: Matrix) -> tuple[Matrix, Matrix]:
        z = ((x - self.center) / self.scale).clip(-3, 3) * self.scale**0.25 / self.rms
        direction = normalize(z)
        angle = normalize(self.references) @ direction
        distance = np.sqrt(np.square(self.references - z).mean(-1))
        return angle + 0.4 * (1 - distance), direction


def accepted(scores: Matrix, terms: Matrix) -> bool:
    """Both broad phase and spectral variability contribute to the final veto."""
    support = min(terms[18:20].mean(), terms[20:].mean())
    return bool(
        scores[-1] >= MIN_SCORE
        and scores[-1] - scores[:-1].max() >= MIN_LEAD
        and scores[-1] + 0.25 * support >= MIN_SUPPORT
        and 0.5 * (terms[3] + terms[4]) >= MIN_PHASE_VARIATION
    )


@dataclass(frozen=True, repr=False)
class PersonalMuse:
    """Use public examples as competing directions. Only the final pair may verify."""

    views: tuple[_View, ...]
    enrollment: Pair

    @classmethod
    def fit(cls, enrollment: Pair, references: list[Pair]) -> "PersonalMuse":
        return cls.calibrate(
            (describe(enrollment[0]), describe(enrollment[1])),
            [(describe(a), describe(b)) for a, b in references],
        )

    @classmethod
    def calibrate(cls, enrollment: Pair, references: list[Pair]) -> "PersonalMuse":
        if len(references) < 6:
            raise ValueError("Incomplete Muse reference bank")
        if np.array_equal(enrollment[0], enrollment[1]):
            raise ValueError("Repeated enrollment summary")
        enrollment = (enrollment[0].copy(), enrollment[1].copy())
        for row in enrollment:
            row.setflags(write=False)
        pairs = [*references, enrollment]
        rows = [_parts(r) for pair in pairs for r in pair]
        return cls(tuple(_View.fit(v) for v in zip(*rows, strict=True)), enrollment)

    def _scores(self, row: Matrix) -> tuple[Matrix, Matrix, Matrix]:
        scores, samples = zip(
            *(view.evaluate(x) for view, x in zip(self.views, _parts(row), strict=True)),
            strict=True,
        )
        # Retain both broadband spatial structure and phase in the vault vector.
        residual = normalize(np.concatenate([samples[0], samples[4], samples[12]]))
        views = np.stack(scores)
        return _WEIGHTS @ views, residual, views[:, -1]

    def _encode(self, row: Matrix, *, enroll: bool) -> Matrix | None:
        scores, residual, terms = self._scores(row)
        if not enroll and not accepted(scores, terms):
            return None
        weights = np.exp(36 * (scores - scores.max()))
        basis = normalize(
            np.concatenate([normalize(self.views[j].references) for j in (0, 4, 12)], axis=1)
        )
        return normalize(weights @ basis + 0.18 * residual)

    def enroll(self) -> Matrix:
        vectors: list[Matrix] = []
        for row in self.enrollment:
            x = self._encode(row, enroll=True)
            if x is None:
                raise ValueError("Invalid enrollment projection")
            vectors.append(x)
        return np.stack(vectors)

    def attempt(self, row: Matrix) -> Matrix | None:
        return self._encode(row, enroll=False)

    def probe(self, volts: Matrix) -> Matrix:
        x = self.attempt(describe(volts))
        if x is None:
            raise ValueError("Outside Muse signal support")
        return x
