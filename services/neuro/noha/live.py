"""Experimental local LSL input. Importing this module never discovers a stream."""

import os
import re
import socket
import sys
from collections.abc import Callable, Generator
from contextlib import contextmanager, suppress
from functools import cache
from importlib import import_module
from math import isfinite
from time import monotonic
from typing import Protocol, cast

import numpy as np
from numpy.typing import NDArray

from .encoder import SAMPLE_RATE

type Samples = NDArray[np.float64]
_MAX_AGE = 0.5
_LOOPBACK = """[ports]
IPv6 = disable
[multicast]
ResolveScope = machine
ListenAddress = 127.0.0.1
Interfaces = {127.0.0.1}
[log]
level = -3
[lab]
KnownPeers = {127.0.0.1}
"""


class LiveError(RuntimeError):
    """Reject an input without exposing its identifiers or samples."""


class _Info(Protocol):
    name: str
    hostname: str
    source_id: str
    uid: str
    stype: str
    sfreq: float
    n_channels: int
    dtype: type[np.float32] | type[np.float64] | str

    def get_channel_names(self) -> list[str] | None: ...
    def get_channel_units(self) -> list[str] | None: ...
    def get_channel_types(self) -> list[str] | None: ...


class _Inlet(Protocol):
    def open_stream(self, *, timeout: float) -> None: ...
    def close_stream(self) -> None: ...
    def get_sinfo(self, *, timeout: float) -> _Info: ...
    def flush(self) -> int: ...
    def pull_chunk(self, *, timeout: float, max_samples: int) -> tuple[Samples, Samples]: ...


class _Backend(Protocol):
    def resolve_streams(self, *, name: str, minimum: int, timeout: float) -> list[_Info]: ...
    def StreamInlet(self, info: _Info, *, recover: bool, max_buffered: int) -> _Inlet: ...
    def local_clock(self) -> float: ...


@cache
def _backend() -> _Backend:
    # liblsl reads configuration only once. Never reuse a possibly network-wide session.
    if "mne_lsl" in sys.modules or "pylsl" in sys.modules:
        raise LiveError("Start a fresh process before opening local LSL")
    try:
        lsl = import_module("mne_lsl.lsl")
        lsl.set_config_content(_LOOPBACK)
        return cast(_Backend, lsl)
    except (ImportError, OSError, RuntimeError, ValueError):
        raise LiveError("Local LSL unavailable. Install the live dependency group.") from None


def _scale(unit: str) -> float:
    units = {"V": 1.0, "mV": 1e-3, "uV": 1e-6, "µV": 1e-6, "μV": 1e-6}
    words = {"volt": 1.0, "millivolt": 1e-3, "microvolt": 1e-6}
    text = (unit or "").strip()
    factor = units.get(text) or words.get(text.casefold().removesuffix("s"))
    if factor is None:
        raise LiveError("Each EEG input must declare voltage units")
    return factor


def _muse_zero(name: str) -> int | None:
    """Restrict an operator-verified unitless outlet to one name and voltage convention."""
    if not name.strip() or not re.fullmatch(r"[\w.(): @+-]{1,128}", name):
        raise LiveError("Specify one exact local EEG stream name")
    outlet = os.environ.get("NOHA_LIVE_MUSE_UV")
    zero = os.environ.get("NOHA_LIVE_MUSE_ZERO")
    if outlet is None and zero is None:
        return None
    if name != outlet or zero not in ("0", "825"):
        raise LiveError("Check the selected Muse outlet and its verified microvolt offset")
    return int(zero)


def _channels(info: _Info, *, unitless_muse: bool) -> tuple[list[int], Samples, str]:
    labels = info.get_channel_names() or []
    units = info.get_channel_units() or []
    kinds = info.get_channel_types()
    if (
        len(labels) != info.n_channels
        or (len(units) != len(labels) and not (unitless_muse and not units))
        or (kinds is not None and len(kinds) != len(labels))
    ):
        raise LiveError("Incomplete EEG channel labels or units")
    labels = [(label or "").strip().upper().removeprefix("EEG_") for label in labels]
    indices: list[int] = []
    for choices in (("AF7",), ("AF8",), ("TP9", "T9"), ("TP10", "T10")):
        found = [i for i, label in enumerate(labels) if label in choices]
        if len(found) != 1 or (kinds is not None and (kinds[found[0]] or "").upper() != "EEG"):
            raise LiveError("Expected four unambiguous frontal and temporal EEG channels")
        indices.append(found[0])
    if labels[indices[2]].startswith("TP") != labels[indices[3]].startswith("TP"):
        raise LiveError("Expected a matched temporal electrode pair")
    montage = "/".join(labels[i] for i in indices)
    if unitless_muse:
        if (
            info.sfreq != 256
            or montage != "AF7/AF8/TP9/TP10"
            or (units and any((units[i] or "").strip() for i in indices))
        ):
            raise LiveError(
                "Expected a unitless 256 Hz Muse outlet with AF7, AF8, TP9 and TP10"
            )
        return indices, np.full(4, 1e-6, dtype=np.float64), montage
    return indices, np.array([_scale(units[i]) for i in indices], dtype=np.float64), montage


def _validate_format(info: _Info) -> None:
    """Also check explicitly supplied metadata before allocating any sample buffers."""
    if (
        info.stype.upper() != "EEG"
        or not 4 <= info.n_channels <= 128
        or info.dtype not in (np.float32, np.float64)
        or not 128 <= info.sfreq <= 1024
        or info.sfreq % 2
    ):
        raise LiveError("Expected 4–128 floating-point EEG channels at an even 128–1024 Hz")


def _validate(info: _Info, name: str) -> None:
    _validate_format(info)
    if (
        info.name != name
        or info.hostname != socket.gethostname()
        or not info.source_id.strip()
        or not info.uid.strip()
    ):
        raise LiveError("Expected a named, local, regular-rate floating-point EEG stream")


class LiveStream:
    """Single-consumer, bounded reads from an explicitly selected local source."""

    def __init__(
        self,
        inlet: _Inlet,
        info: _Info,
        clock: Callable[[], float],
        *,
        muse_zero: int | None = None,
    ) -> None:
        _validate_format(info)
        self._inlet = inlet
        self._clock = clock
        self._rate = int(info.sfreq)
        self._width = info.n_channels
        if muse_zero not in (None, 0, 825):
            raise LiveError("Invalid Muse voltage offset")
        self._muse_zero = muse_zero
        self._indices, self._scales, montage = _channels(
            info, unitless_muse=muse_zero is not None
        )
        self.profile = f"{montage}/{self._rate}"
        if muse_zero is not None:
            self.profile += f"/unitless-uV/{muse_zero}"
        self._last: float | None = None
        self._span_start = 0.0
        self._span_count = 0
        self._closed = False
        self.captured_at = 0.0

    def close(self) -> None:
        """Prevent a failed or closed stream from silently resuming."""
        if not self._closed:
            self._closed = True
            self.captured_at = 0.0
            with suppress(Exception):
                self._inlet.close_stream()

    def read(self, seconds: float, *, fresh: bool = True) -> Samples:
        """Return AF7, AF8 and a temporal pair in volts. Continue only with fresh=False."""
        if self._closed:
            raise LiveError("LSL input closed")
        try:
            if not 0.5 <= seconds <= 60 or (seconds * 2) % 1:
                raise LiveError("Use half-second increments from 0.5 to 60 seconds")
            return self._capture(seconds, fresh or self._last is None)
        except LiveError:
            self.close()
            raise
        except (
            ArithmeticError,
            AttributeError,
            ImportError,
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ):
            self.close()
            raise LiveError("Local EEG acquisition failed") from None

    def _capture(self, seconds: float, fresh: bool) -> Samples:
        previous = self._last
        if fresh:
            self._inlet.flush()
            self._last = None
            self._span_count = 0
        start = self._clock()
        deadline = start + seconds + 1
        total = int(seconds * self._rate)
        samples = np.empty((total, 4), dtype=np.float64)
        used = 0
        first = start
        while used < total:
            remaining = deadline - self._clock()
            if not isfinite(remaining) or remaining <= 0:
                raise LiveError("EEG acquisition timed out")
            count = min(self._rate // 8, total - used)
            chunk, stamps = self._inlet.pull_chunk(
                timeout=min(_MAX_AGE, remaining), max_samples=count
            )
            now = self._clock()
            if (
                stamps.dtype.kind != "f"
                or chunk.dtype.kind != "f"
                or chunk.dtype.itemsize not in (4, 8)
                or not 0 < stamps.size <= count
                or stamps.ndim != 1
                or chunk.shape != (stamps.size, self._width)
                or not np.isfinite(stamps).all()
                or not now <= deadline
                or not -0.01 <= now - float(stamps[-1]) <= _MAX_AGE
            ):
                raise LiveError("Missing, delayed or invalid EEG samples")
            # A flush cannot remove samples already in flight when a prompt appeared.
            if fresh and not used:
                keep = stamps >= start
                if previous is not None:
                    keep &= stamps > previous
                stamps, chunk = stamps[keep], chunk[keep]
                if not stamps.size:
                    continue
            intervals = (
                np.diff(stamps) if self._last is None else np.diff(stamps, prepend=self._last)
            )
            if np.any(np.abs(intervals * self._rate - 1) > 0.5):
                raise LiveError("EEG sample gap or clock discontinuity")
            if not used:
                first = float(stamps[0])
                if fresh and first - start > _MAX_AGE:
                    raise LiveError("EEG acquisition started too late")
            self._last = float(stamps[-1])
            # MNE-LSL reuses its pull buffers on subsequent calls.
            block = np.array(chunk[:, self._indices], dtype=np.float64, copy=True)
            if self._muse_zero is not None:
                block -= self._muse_zero
                if np.any(np.abs(block) >= 825):
                    raise LiveError("Muse signal at or beyond the selected voltage limits")
            block *= self._scales
            if not np.isfinite(block).all() or np.any(np.abs(block) >= 0.002):
                raise LiveError("Invalid EEG amplitude")
            samples[used : used + stamps.size] = block
            used += stamps.size

        if self._last is None or abs(self._last - first - (total - 1) / self._rate) > 0.02:
            raise LiveError("EEG timestamps do not match the declared rate")
        # The live monitor reads half-seconds. Sum their timing error across up to
        # one enrollment interval so a sustained rate mismatch cannot pass in slices.
        if not self._span_count:
            self._span_start = first
        self._span_count += total
        elapsed = self._last - self._span_start
        if abs(elapsed - (self._span_count - 1) / self._rate) > 0.02:
            raise LiveError("EEG clock drift exceeds the declared rate tolerance")
        if self._span_count >= 60 * self._rate:
            self._span_count = 0
        blocks = samples.reshape(-1, self._rate // 2, 4)
        if self._muse_zero is not None and np.any(np.abs(np.median(blocks, axis=1)) > 250e-6):
            raise LiveError("Check Muse voltage offset and electrode contact")
        if np.any(np.ptp(blocks, axis=1) < 0.5e-6):
            raise LiveError("Poor contact or flat EEG channel")
        if self._rate != SAMPLE_RATE:
            resample = import_module("scipy.signal").resample_poly
            samples = np.asarray(
                resample(samples, SAMPLE_RATE, self._rate, axis=0, padtype="line"),
                dtype=np.float64,
            )
        delay = self._clock() - self._last
        if not -0.01 <= delay <= _MAX_AGE:
            raise LiveError("Delayed EEG block")
        self.captured_at = monotonic() - max(delay, 0)
        return np.ascontiguousarray(samples.T)


@contextmanager
def open_stream(name: str) -> Generator[LiveStream]:
    """Open one local stream by exact name. Never list, record or relay samples."""
    muse_zero = _muse_zero(name)
    backend = _backend()
    inlet = None
    try:
        matches = backend.resolve_streams(name=name, minimum=2, timeout=1.5)
        if len(matches) != 1:
            raise LiveError("Expected exactly one matching local EEG stream")
        selected = matches[0]
        _validate(selected, name)
        inlet = backend.StreamInlet(selected, recover=False, max_buffered=2)
        inlet.open_stream(timeout=2)
        info = inlet.get_sinfo(timeout=2)
        _validate(info, name)
        if (
            selected.uid,
            selected.source_id,
            selected.sfreq,
            selected.n_channels,
            selected.dtype,
        ) != (
            info.uid,
            info.source_id,
            info.sfreq,
            info.n_channels,
            info.dtype,
        ):
            raise LiveError("EEG source changed while opening")
        stream = LiveStream(inlet, info, backend.local_clock, muse_zero=muse_zero)
    except Exception as exc:
        if inlet is not None:
            with suppress(Exception):
                inlet.close_stream()
        if isinstance(exc, LiveError):
            raise
        raise LiveError("Could not open the selected local EEG stream") from None
    try:
        yield stream
    finally:
        stream.close()
