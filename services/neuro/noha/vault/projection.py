"""Experimental BCH gate. The caller must encrypt the full helper record."""

from functools import cache
from hashlib import shake_256
from importlib import import_module
from secrets import token_bytes
from struct import Struct
from typing import Protocol, cast

import numpy as np
from numpy.typing import ArrayLike, NDArray

type Bits = NDArray[np.uint8]
type Matrix = NDArray[np.float64]

# BCH(511, 259, d=61), shortened by three bits, big-endian bit packing.
WORD = 508
POOL = 2048
_HELPER = Struct(f">H32s{2 * WORD}s{(WORD + 7) // 8}s")
HELPER_SIZE = _HELPER.size


class _Code(Protocol):
    def encode(self, message: Bits) -> Bits: ...
    def decode(self, codeword: Bits, *, errors: bool) -> tuple[Bits, int]: ...


@cache
def _code() -> _Code:
    """Keep the optional JIT startup out of signal capture and mock mode."""
    return cast(_Code, import_module("galois").BCH(511, d=61))


def _project(samples: Matrix, key: bytes) -> Matrix:
    if samples.ndim != 2 or not 16 <= samples.shape[1] <= 2048:
        raise ValueError("Invalid embedding dimensions")
    norms = np.linalg.norm(samples, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms <= 0):
        raise ValueError("Invalid embedding")
    width = samples.shape[1]
    # A seeded stream fixes the planes independently of NumPy RNG versions.
    stream = shake_256(b"noha/projection/v1" + key).digest(POOL * width)
    planes = np.frombuffer(stream, np.uint8).reshape(POOL, width).astype(np.float64) - 127.5
    planes /= np.linalg.norm(planes, axis=1, keepdims=True)
    return (samples / norms) @ planes.T


def commit(sessions: ArrayLike, secret: bytearray) -> bytes:
    """Select stable signs across enrollment sessions, then mask a random codeword."""
    if len(secret) != 32:
        raise ValueError("Expected a 32-byte gate secret")
    samples = np.asarray(sessions, dtype=np.float64)
    if samples.ndim != 2 or samples.shape[0] < 2:
        raise ValueError("Provide at least two enrollment sessions")
    key = token_bytes(32)
    scores = _project(samples, key)
    lower, upper = scores.min(axis=0), scores.max(axis=0)
    # Negative margins indicate a disagreement across sessions.
    margin = np.maximum(lower, -upper)
    indices = np.argsort(-margin, kind="stable")[:WORD]
    if margin[indices[-1]] <= 0:
        raise ValueError("Insufficient reliable bits")
    signs = (lower[indices] > 0).astype(np.uint8)
    message = np.unpackbits(np.frombuffer(secret, np.uint8))
    try:
        word = np.asarray(_code().encode(message), dtype=np.uint8)
        offset = np.packbits(signs ^ word).tobytes()
        word.fill(0)
        return _HELPER.pack(samples.shape[1], key, indices.astype(">u2").tobytes(), offset)
    finally:
        message.fill(0)


def recover(helper: bytes, sample: ArrayLike) -> bytearray:
    """Decode a candidate secret. Only an authenticated unwrap confirms success."""
    if len(helper) != HELPER_SIZE:
        raise ValueError("Invalid helper record")
    width, key, selected, packed = _HELPER.unpack(helper)
    indices = np.frombuffer(selected, dtype=">u2")
    vector = np.asarray(sample, dtype=np.float64)
    if vector.shape != (width,) or np.any(indices >= POOL):
        raise ValueError("Invalid gate input")
    signs = (_project(vector[None, :], key)[0, indices] > 0).astype(np.uint8)
    word = signs ^ np.unpackbits(np.frombuffer(packed, np.uint8), count=WORD)
    try:
        decoded, errors = _code().decode(word, errors=True)
        try:
            if errors < 0:
                raise ValueError("Unable to recover gate secret")
            return bytearray(np.packbits(np.asarray(decoded, dtype=np.uint8)))
        finally:
            decoded.fill(0)
    finally:
        word.fill(0)


def warm_decoder() -> None:
    """Compile the research decoder before entering a time-limited sensor challenge."""
    _, errors = _code().decode(np.zeros(WORD, dtype=np.uint8), errors=True)
    if errors != 0:
        raise RuntimeError("BCH self-test failed")
