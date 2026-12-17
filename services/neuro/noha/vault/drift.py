"""Optional inner binary simplex code for noisy visit embeddings. See ml/DRIFT.md."""

from dataclasses import dataclass
from hashlib import shake_256
from math import isfinite, sqrt
from secrets import token_bytes
from struct import Struct

import numpy as np
from numpy.typing import ArrayLike, NDArray

type Bits = NDArray[np.uint8]
type Matrix = NDArray[np.float64]
type Indices = NDArray[np.uint16]

# Each 4-bit BCH chunk maps to the 15 distinct nonzero linear forms on four bits.
_NIBBLES = np.unpackbits(np.arange(16, dtype=np.uint8)[:, None], axis=1)[:, -4:]
_BOOK = (_NIBBLES @ _NIBBLES[1:].T) % 2
_BIPOLAR = 2.0 * _BOOK - 1.0

_TAG = b"NHD1"
_DOMAIN = b"noha/projection/drift-v1"
_BATCH = 256
POOL = 49_152
PLANES = 127 * 15
_HELPER = Struct(f">4sH32s{2 * PLANES}s{(PLANES + 7) // 8}s")
HELPER_SIZE = _HELPER.size
_DAY_TAG = b"NHD2"
_DAY_HEADER = Struct(">4sd")
DAY_HELPER_SIZE = HELPER_SIZE + _DAY_HEADER.size - len(_TAG)


@dataclass(frozen=True, slots=True)
class DayProfile:
    """Research-only minimum correlation for the authenticated visit helper."""

    cutoff: float

    def __post_init__(self) -> None:
        # A unit projection has magnitude at most one before width scaling.
        if (
            type(self.cutoff) not in (int, float, np.float32, np.float64)
            or not 0 < self.cutoff <= sqrt(2048)
            or not isfinite(self.cutoff)
        ):
            raise ValueError("Invalid day profile cutoff")


def day_profile(helper: bytes) -> DayProfile:
    """Recover the original cutoff from a versioned helper for reissue."""
    if len(helper) != DAY_HELPER_SIZE:
        raise ValueError("Invalid day helper length")
    tag, cutoff = _DAY_HEADER.unpack_from(helper)
    if tag != _DAY_TAG:
        raise ValueError("Invalid day helper version")
    return DayProfile(cutoff)


def _unit(samples: Matrix) -> Matrix:
    norms = np.linalg.norm(samples, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms <= 0):
        raise ValueError("Invalid embedding")
    return samples / norms


def _project(samples: Matrix, key: bytes, indices: Indices) -> Matrix:
    """Evaluate only the requested planes, with at most 256 dense rows at once."""
    width = samples.shape[1]
    prefix = _DOMAIN + key + width.to_bytes(2, "big")
    scores = np.empty((len(samples), len(indices)), dtype=np.float64)
    for start in range(0, len(indices), _BATCH):
        block = indices[start : start + _BATCH]
        stream = b"".join(
            shake_256(prefix + int(i).to_bytes(2, "big")).digest(width) for i in block
        )
        planes = np.frombuffer(stream, np.uint8).reshape(-1, width).astype(np.float64)
        planes -= 127.5
        planes /= np.sqrt(np.einsum("ij,ij->i", planes, planes))[:, None]
        scores[:, start : start + len(block)] = samples @ planes.T
        del planes, stream
    return scores


def mask(sessions: ArrayLike, word: Bits, *, profile: DayProfile | None = None) -> bytes:
    """Select stable signs in two or three blocks and mask one concatenated codeword."""
    samples = np.asarray(sessions, dtype=np.float64)
    if (
        samples.ndim != 2
        or samples.shape[0] not in (2, 3)
        or not 16 <= samples.shape[1] <= 2048
    ):
        raise ValueError("Expected two or three enrollment embeddings of width 16 to 2048")
    if word.shape != (508,) or np.any(word > 1):
        raise ValueError("Expected a binary BCH word")
    key = token_bytes(32)
    scores = _project(_unit(samples), key, np.arange(POOL, dtype=np.uint16))
    lower, upper = scores.min(axis=0), scores.max(axis=0)
    margin = np.maximum(lower, -upper)
    chosen = np.argsort(-margin, kind="stable")[:PLANES]
    if margin[chosen[-1]] <= 0:
        raise ValueError("Insufficient reliable bits")
    # Index order discards the ranking and mixes strengths within each 15-bit block.
    indices = np.sort(chosen).astype(">u2")
    signs = (lower[indices] > 0).astype(np.uint8)
    symbols = np.packbits(word.reshape(-1, 4), axis=1).ravel() >> 4
    inner = _BOOK[symbols].ravel()
    try:
        offset = np.packbits(signs ^ inner).tobytes()
        helper = _HELPER.pack(_TAG, samples.shape[1], key, indices.tobytes(), offset)
        if profile is None:
            return helper
        return _DAY_HEADER.pack(_DAY_TAG, profile.cutoff) + helper[len(_TAG) :]
    finally:
        symbols.fill(0)
        inner.fill(0)
        signs.fill(0)


def _correlations(helper: bytes, sample: ArrayLike) -> Matrix:
    """Return the 16 bipolar correlations for each of the 127 symbols."""
    if len(helper) != HELPER_SIZE:
        raise ValueError("Invalid helper length")
    tag, width, key, selected, packed = _HELPER.unpack(helper)
    indices = np.frombuffer(selected, dtype=">u2")
    vector = np.asarray(sample, dtype=np.float64)
    if (
        tag != _TAG
        or not 16 <= width <= 2048
        or vector.shape != (width,)
        or indices[-1] >= POOL
        or np.any(indices[1:] <= indices[:-1])
        or packed[-1] & 0x7F
    ):
        raise ValueError("Invalid drift input")
    scores = _project(_unit(vector[None, :]), key, indices)[0]
    offset = np.unpackbits(np.frombuffer(packed, np.uint8), count=PLANES)
    scores[offset == 1] *= -1
    # Correlate with all 16 bipolar words once. Ambiguous symbols have no unique winner.
    correlations = scores.reshape(-1, 15) @ _BIPOLAR.T
    if np.any((correlations == correlations.max(axis=1, keepdims=True)).sum(axis=1) != 1):
        raise ValueError("Ambiguous simplex symbol")
    return correlations


def _strength(helper: bytes, correlations: Matrix) -> float:
    width = _HELPER.unpack(helper)[1]
    value = float(correlations.max(axis=1).sum()) * sqrt(width) / PLANES
    if not isfinite(value):
        raise ValueError("Invalid simplex response")
    return value


def _confidence(helper: bytes, sample: ArrayLike) -> float:  # pyright: ignore[reportUnusedFunction]
    """Offline calibration only, using an unbound drift-v1 helper."""
    return _strength(helper, _correlations(helper, sample))


def unmask(helper: bytes, sample: ArrayLike) -> Bits:
    """Enforce the sealed cutoff before returning any candidate for BCH decoding."""
    profile = None
    if len(helper) == DAY_HELPER_SIZE:
        profile = day_profile(helper)
        helper = _TAG + helper[_DAY_HEADER.size :]
    correlations = _correlations(helper, sample)
    if profile is not None and not _strength(helper, correlations) >= profile.cutoff:
        raise ValueError("Unable to recover gate secret")
    return _NIBBLES[correlations.argmax(axis=1)].ravel()
