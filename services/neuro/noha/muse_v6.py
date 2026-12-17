"""Muse S replay encoder. Only first-day waveforms enter calibration."""

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from data import muse as source

from . import muse
from .encoder import Matrix, normalize
from .muse import _TIME, _coherence, _tapers  # pyright: ignore[reportPrivateUsage]

MIN_CLEAN = 24
CUTOFF = 1.97
_UNSUPPORTED = "Outside Muse signal support"
_I, _J = np.triu_indices(4, 1)
_U, _V = np.triu_indices(4)
# Left/right differences, frontal vs temporal, and common mode.
_MONTAGE: Matrix = np.array(
    [
        [1.0, -1, 0, 0],
        [0, 0, 1.0, -1],
        [0.5**0.5, 0.5**0.5, -(0.5**0.5), -(0.5**0.5)],
        [0.5**0.5] * 4,
    ]
) / np.sqrt(2)
_BASIS = np.cos(np.pi / 38 * np.outer(np.arange(22), np.arange(38) + 0.5)) / np.sqrt(19)
_BASIS[0] /= np.sqrt(2)
_FREQUENCY = np.arange(38) + 2.5


def _log(c: muse.Spectrum) -> muse.Spectrum:
    w, v = np.linalg.eigh(c)
    return (v * np.log(w.clip(1e-7))[..., None, :]) @ v.conj().swapaxes(-2, -1)


def epochs(volts: Matrix) -> Matrix:
    """Compute the two sets of features with one multitaper transform per epoch."""
    if len(volts) < MIN_CLEAN or not source.quality(volts).all():
        raise ValueError("Insufficient clean Muse EEG")
    x = volts * 1e6
    x = x - x.mean(-1, keepdims=True) - (x @ _TIME)[..., None] * _TIME / (_TIME @ _TIME)
    fft = np.fft.rfft(x[..., None, :] * _tapers())[..., 8:160]
    y = fft.reshape(len(x), 4, 7, 38, 4).transpose(0, 3, 1, 2, 4).reshape(len(x), 38, 4, 28)
    c = y @ y.conj().swapaxes(-1, -2) / 28
    w = np.linalg.eigvalsh(c)
    if not np.isfinite(w).all() or (w[..., 0] <= 1e-10).any():
        raise ValueError("Inconsistent Muse signal")
    spatial = _log(c)
    power = np.diagonal(c, axis1=-2, axis2=-1).real
    bipolar = power[..., _I] + power[..., _J] - 2 * c.real[..., _I, _J]
    partial = _coherence(np.linalg.inv(c + np.eye(4) * 1e-7))

    rotated: muse.Spectrum = _MONTAGE @ c @ _MONTAGE.T
    sd = np.sqrt(np.diagonal(rotated, axis1=-2, axis2=-1).real.clip(1e-8))
    lag = rotated.imag[..., _I, _J] / (sd[..., _I] * sd[..., _J])
    # Whiten within this epoch. Frequency weighting limits low-bin dominance.
    ref = (c.real * _FREQUENCY[None, :, None, None]).mean(1, keepdims=True)
    e, v = np.linalg.eigh(ref)
    inv = (v * e.clip(1e-7)[..., None, :] ** (-0.5)) @ v.swapaxes(-2, -1)
    flat = _log(inv @ c @ inv)
    return np.concatenate(
        (
            spatial.real[..., _U, _V],
            partial,
            _coherence(c),
            spatial.imag[..., _I, _J],
            np.log(bipolar.clip(1e-7)),
            lag,
            flat.real[..., _U, _V],
            flat.imag[..., _I, _J],
        ),
        axis=-1,
    )


class Reading(NamedTuple):
    contact: Matrix
    spectrum: Matrix


def summarize(features: Matrix) -> Reading:
    """Preserve the distribution across epochs as well as the trimmed mean."""
    n = len(features)
    if n < MIN_CLEAN:
        raise ValueError("Insufficient clean Muse EEG")
    s = np.sort(features, axis=0)
    k = int(0.15 * n)
    clean = s[k : n - k]
    mean = clean.mean(0)
    t = (n - 1) * 0.35
    i = int(t)
    partial = s[i, :, 10:16] + (t - i) * (s[i + 1, :, 10:16] - s[i, :, 10:16])
    projected = _BASIS[:12] @ mean
    contact = np.concatenate(
        (
            (_BASIS[:12] @ partial).ravel(),
            projected[:, 34:40].ravel(),
            (_BASIS[8:22] @ mean[:, 40:]).ravel(),
        )
    )
    parts = [
        projected[:, :10],
        projected[:, 10:16],
        projected[:, 22:28],
        projected[2:, :10],
        projected[:, :34],
    ]
    parts.extend(_BASIS[:12] @ row[:, :34] for row in (clean.std(0), s[k], s[-1 - k]))
    return Reading(contact, np.concatenate([a.ravel() for a in parts]))


def describe(volts: Matrix) -> Reading:
    return summarize(epochs(volts))


def _blocks(x: Matrix, splits: list[int]) -> Matrix:
    return normalize(
        np.concatenate([normalize(v) for v in np.split(x, splits, axis=-1)], axis=-1)
    )


def _contacts(z: Matrix) -> Matrix:
    return _blocks(z.clip(-4, 4), [72, 144])


def _spectra(z: Matrix, weights: Matrix) -> Matrix:
    return _blocks(z.clip(-3, 3) * weights, [120, 192, 264, 364, 772, 1180, 1588])


def _pair(a: Matrix, b: Matrix, q: Matrix) -> Matrix:
    """Coherence and lag use the midpoint. Fine structure must match both halves."""
    center = 0.5 * (a + b)
    partial = normalize(center[:, :72]) @ normalize(q[:72])
    lag = normalize(center[:, 72:144]) @ normalize(q[72:144])
    fine = normalize(q[144:])
    return (
        partial
        + 0.1 * lag
        + 0.1 * np.minimum(normalize(a[:, 144:]) @ fine, normalize(b[:, 144:]) @ fine)
    )


@dataclass(frozen=True, repr=False)
class OneDayMuse:
    first: Matrix
    second: Matrix
    center: Reading
    scale: Reading
    weights: Matrix
    directions: Matrix
    contact_map: Matrix
    spectrum_map: Matrix

    @classmethod
    def fit(cls, readings: list[tuple[Matrix, Matrix]]) -> "OneDayMuse":
        return cls.calibrate([(describe(a), describe(b)) for a, b in readings])

    @classmethod
    def calibrate(cls, rows: list[tuple[Reading, Reading]]) -> "OneDayMuse":
        if len(rows) < 3:
            raise ValueError("Need a Muse S calibration group")
        a = np.stack([x.contact for x, _ in rows])
        b = np.stack([x.contact for _, x in rows])
        ref = (a + b) * 0.5
        c = ref.mean(0)
        scale = np.sqrt(ref.std(0).clip(1e-5))
        h = _contacts((ref - c) / scale)
        ridge = h.T @ np.linalg.inv(h @ h.T + 0.2 * np.eye(len(h)))
        s = np.stack([x.spectrum for x, _ in rows] + [x.spectrum for _, x in rows])
        m = s.mean(0)
        sd = s.std(0).clip(1e-6)
        z = ((s - m) / sd).clip(-3, 3)
        za, zb = np.split(z, 2)
        weights = sd**0.25 * (1 + 2 * np.square(za - zb).mean(0)) ** (-0.4)
        t = normalize(_spectra(za, weights) + _spectra(zb, weights))
        e, u = np.linalg.eigh(t @ t.T)
        w = (u * (e + 0.2) ** (-0.8)) @ u.T
        return cls(
            a,
            b,
            Reading(c, m),
            Reading(scale, sd),
            weights,
            h,
            ridge,
            t.T @ (w + 0.2 * np.eye(len(t))),
        )

    def encode(
        self, row: Reading, *, enrollment: bool = False, individual: bool = False
    ) -> Matrix:
        x = _contacts((row.contact - self.center.contact) / self.scale.contact)
        z = _spectra((row.spectrum - self.center.spectrum) / self.scale.spectrum, self.weights)
        support = _pair(self.first, self.second, row.contact)
        spectral = z @ self.spectrum_map
        joint = support + 0.3 * (x @ self.contact_map) + 0.25 * spectral
        leader = int(joint.argmax())
        # Require agreement, a lead on each scale and absolute evidence.
        # A lone new enrollment with fixed public references has a stricter floor.
        if not enrollment and not (
            joint[leader] >= (1.19 if individual else 1.15)
            and joint[leader] - np.partition(joint, -2)[-2] >= 0.07
            and spectral[leader] >= 0.20
            and spectral[leader] - np.partition(spectral, -2)[-2] >= 0.025
            and support[leader] >= 1.045
        ):
            raise ValueError(_UNSUPPORTED)
        # The projection uses continuous weights over the full calibration group
        # and retains the reading's own residual, including at enrollment.
        weights = np.exp(36 * (joint - joint.max()))
        return normalize(weights @ self.directions + 0.18 * x)

    def enroll(self, reads: tuple[Matrix, Matrix]) -> Matrix:
        return np.stack([self.encode(describe(v), enrollment=True) for v in reads])

    def probe(self, volts: Matrix) -> Matrix:
        return self.encode(describe(volts))
