"""Local Muse S lab visits from Anders et al., UNIVERSE, doi:10.5281/zenodo.10371068.

Subtract 825 µV from the 0–1650 µV ADC values. Epochs with a saturated
channel, partial EEG row or inconsistent clock fail before feature extraction.
"""

import argparse
import itertools
import json
import re
import struct
import zlib
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Any
from urllib.request import Request, urlopen

import numpy as np

from data import muse

MANIFEST = Path(__file__).with_suffix(".json")
MANIFEST_SHA256 = "5fd52ba0ffc1f503b3b7a3ea672ea500acb23e50d2de843a242637c2978e50c5"
CACHE = Path(__file__).parent / "cache" / "universe"
URL = "https://zenodo.org/api/records/10371068/files/{archive}/content"
ARCHIVES = {
    "UNIVERSE_UN_101_to_UN_112.zip": 10_215_721_272,
    "UNIVERSE_UN_113_to_UN_124.zip": 10_071_192_445,
}
PEOPLE = tuple(i for i in range(101, 125) if i not in (112, 120))
SIZE = 6 * 1024 * 1024
START, STOP = 60, 540
MAX_GAP = 0.25
MAX_BYTES = 180_000_000
CHANNELS = tuple(f"RAW_{channel}".encode() for channel in muse.CHANNELS)


@dataclass(frozen=True, slots=True)
class Pin:
    file: str
    archive: str
    start: int
    size: int
    sha256: str

    @property
    def person(self) -> str:
        return self.file[:6]

    @property
    def member(self) -> bytes:
        return f"UNIVERSE/{self.person}/{self.file[7:11]}/Raw/Muse/Muse.csv".encode()


def manifest() -> list[Pin]:
    encoded = MANIFEST.read_bytes()
    if sha256(encoded).hexdigest() != MANIFEST_SHA256:
        raise ValueError("UNIVERSE source manifest checksum mismatch")
    rows = json.loads(encoded)
    pins = [Pin(**row) for row in rows]
    expected = [f"UN_{person}_Lab{lab}.bin" for person in PEOPLE for lab in (1, 2)]
    if [p.file for p in pins] != expected or len({p.sha256 for p in pins}) != len(expected):
        raise ValueError("Incomplete or repeated UNIVERSE sources")
    for pin in pins:
        archive = tuple(ARCHIVES)[0 if int(pin.person[3:]) < 113 else 1]
        if (
            pin.archive != archive
            or type(pin.start) is not int
            or not 0 <= pin.start <= ARCHIVES[archive] - SIZE
            or pin.size != SIZE
            or not re.fullmatch("[0-9a-f]{64}", pin.sha256)
        ):
            raise ValueError("Invalid UNIVERSE range or checksum")
    for archive in ARCHIVES:
        offsets = sorted(p.start for p in pins if p.archive == archive)
        if any(b < a + SIZE for a, b in itertools.pairwise(offsets)):
            raise ValueError("Overlapping ZIP prefixes")
    return pins


def _payload(pin: Pin, raw: bytes) -> bytes:
    """Verify the entire range and the local ZIP header before opening a deflate stream."""
    if len(raw) != pin.size or sha256(raw).hexdigest() != pin.sha256:
        raise ValueError("UNIVERSE prefix checksum mismatch")
    if len(raw) < 30 or raw[:4] != b"PK\x03\x04" or struct.unpack_from("<HH", raw, 6) != (0, 8):
        raise ValueError("Expected unencrypted deflated ZIP member")
    name, extra = struct.unpack_from("<HH", raw, 26)
    start = 30 + name + extra
    if raw[30 : 30 + name] != pin.member or start >= len(raw):
        raise ValueError("Unexpected UNIVERSE member name or header length")
    return raw[start:]


def _local(pin: Pin) -> bytes:
    path = CACHE / pin.file
    if CACHE.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError("Missing or unsafe UNIVERSE cache entry")
    if path.stat().st_size != pin.size:
        raise ValueError("Incomplete UNIVERSE prefix")
    return _payload(pin, path.read_bytes())


def download() -> None:
    """Explicit opt-in only. Cache a verified HTTPS byte range, never an entire archive."""
    if CACHE.is_symlink():
        raise ValueError("Unsafe UNIVERSE cache")
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
    for pin in manifest():
        dest = CACHE / pin.file
        if dest.exists():
            _local(pin)
            continue
        span = f"{pin.start}-{pin.start + pin.size - 1}"
        request = Request(
            URL.format(archive=pin.archive),
            headers={"Range": f"bytes={span}", "Accept-Encoding": "identity"},
        )
        with urlopen(request, timeout=120) as response:
            if (
                response.status != 206
                or not response.geturl().startswith("https://")
                or response.headers.get("Content-Range")
                != f"bytes {span}/{ARCHIVES[pin.archive]}"
            ):
                raise ValueError("Unexpected Zenodo byte range")
            raw = response.read(pin.size + 1)
        _payload(pin, raw)
        with TemporaryDirectory(dir=CACHE) as temp:
            stage = Path(temp) / pin.file
            stage.write_bytes(raw)
            stage.chmod(0o600)
            stage.replace(dest)


def _lines(payload: bytes) -> Iterator[bytes]:
    """The ZIP prefix generally ends in the middle of a CSV row."""
    inflater = zlib.decompressobj(-15)
    pending = b""
    total = 0
    for start in range(0, len(payload), 65536):
        chunk = inflater.decompress(payload[start : start + 65536], 8 * 1024 * 1024)
        total += len(chunk)
        if inflater.unconsumed_tail or inflater.unused_data or total > MAX_BYTES:
            raise ValueError("Unexpected compressed UNIVERSE data")
        rows = (pending + chunk).split(b"\n")
        pending = rows.pop()
        if len(pending) > 4096:
            raise ValueError("Truncated UNIVERSE CSV structure")
        yield from rows


def _rows(payload: bytes) -> Iterator[tuple[datetime, list[bytes]]]:
    lines = _lines(payload)
    header = next(lines, b"").rstrip(b"\r").split(b",")
    if header[0] != b"TimeStamp" or any(header.count(key) != 1 for key in CHANNELS):
        raise ValueError("Unexpected Muse S header")
    columns = [header.index(key) for key in CHANNELS]
    limit = max(columns) + 1
    for line in lines:
        # Only the clock and four numeric EEG fields enter the reader. Event
        # text following these columns can contain commas and quotes.
        fields = line.split(b",", limit)
        if len(fields) < limit:
            raise ValueError("Short Muse S row")
        values = [fields[i] for i in columns]
        if not any(values):
            continue
        if not all(values):
            # Retain partially missing samples at the original time. The
            # entire affected epoch fails, with no interpolation.
            values = [value or b"nan" for value in values]
        yield datetime.fromisoformat(fields[0].decode("ascii")), values


@dataclass(frozen=True, repr=False)
class Capture:
    start: datetime
    volts: muse.Signal
    timing: muse.Mask
    rails: muse.Mask
    span: float
    maximum_gap: float

    def screened(self) -> muse.Signal:
        """Keep sample positions. One out-of-range sentinel rejects a whole damaged epoch."""
        values = self.volts.copy()
        values[np.isnan(values)] = 1e-3
        blocked = np.flatnonzero(self.timing | self.rails)
        values[0, blocked * muse.SAMPLES] = 1e-3
        return values

    def _usable(self) -> muse.Mask:
        n = len(self.timing)
        epochs = self.screened()[:, : n * muse.SAMPLES].reshape(4, n, muse.SAMPLES)
        return muse.quality(epochs.transpose(1, 0, 2)).all(axis=1)

    def readings(self, extended: bool) -> muse.Signal:
        if not extended:
            return self.screened()
        # Secondary protocol only. The verifier halves the chronological list
        # of clean whole epochs. No spectral window straddles a discarded block.
        usable = self._usable()
        if not usable.any():
            return self.screened()
        raw = self.volts[:, : len(usable) * muse.SAMPLES].reshape(4, -1, muse.SAMPLES)
        return raw[:, usable].reshape(4, -1)

    def counts(self, extended: bool = False) -> dict[str, float | int]:
        usable = self._usable()
        n = len(usable)
        clean = int(usable.sum())
        a = clean // 2 if extended else int(usable[: n // 2].sum())
        return {
            "samples": self.volts.shape[1],
            "recorded_seconds": self.volts.shape[1] / muse.HZ,
            "elapsed_seconds": self.span,
            "maximum_gap_seconds": self.maximum_gap,
            "epochs": n,
            "timing_failures": int(self.timing.sum()),
            "rail_failures": int(self.rails.sum()),
            "missing_channel_samples": int(np.isnan(self.volts).sum()),
            "clean_a": a,
            "clean_b": clean - a,
            "rejected_epochs": n - clean,
        }


def _capture(payload: bytes, extended: bool = False) -> Capture:
    """Use [60, 540) or [60, end of prefix) from the first EEG row in acquisition order."""
    first = None
    times: list[float] = []
    samples: list[list[bytes]] = []
    for stamp, values in _rows(payload):
        if first is None:
            first = stamp
        elapsed = (stamp - first).total_seconds()
        if not extended and elapsed >= STOP:
            break
        if stamp.date() != first.date():
            raise ValueError("Muse S capture crosses midnight")
        if elapsed >= START:
            times.append(elapsed)
            samples.append(values)
    if first is None or not times:
        raise ValueError("No EEG in the prespecified UNIVERSE interval")
    raw = np.asarray(samples, dtype=np.float64)
    clock = np.asarray(times)
    gaps = np.diff(clock)
    if np.isinf(raw).any() or (gaps < 0).any():
        raise ValueError("Infinite sample or reversed Muse S clock")
    n = len(samples) // muse.SAMPLES
    size = n * muse.SAMPLES
    # Bluetooth acquisition can timestamp many consecutive samples in one packet.
    # Reject a large internal jump or an inconsistent total duration within an epoch.
    ticks = clock[:size].reshape(n, muse.SAMPLES)
    width = (muse.SAMPLES - 1) / muse.HZ
    timing = (np.diff(ticks) > MAX_GAP).any(axis=1) | (
        np.abs(ticks[:, -1] - ticks[:, 0] - width) > MAX_GAP
    )
    rails = ((raw[:size] <= 0) | (raw[:size] >= 1650)).reshape(n, muse.SAMPLES, 4)
    return Capture(
        first + timedelta(seconds=times[0]),
        (raw.T - 825.0) * 1e-6,
        timing,
        rails.any(axis=(1, 2)),
        times[-1] - times[0],
        float(gaps.max(initial=0)),
    )


def load(pin: Pin, extended: bool = False) -> Capture:
    return _capture(_local(pin), extended)


def visits() -> list[tuple[Pin, datetime]]:
    """Identify dates using the first raw EEG timestamp, independently of signal quality."""
    result = []
    for first, second in itertools.batched(manifest(), 2):
        pair = []
        for pin in (first, second):
            row = next(_rows(_local(pin)), None)
            if row is None:
                raise ValueError("No EEG timestamp in UNIVERSE prefix")
            stamp, _ = row
            pair.append((pin, stamp))
        if first.person != second.person or pair[0][1].date() >= pair[1][1].date():
            raise ValueError("Expected two distinct chronological lab dates per person")
        result.extend(pair)
    return result


def _summary(rows: list[dict[str, float | int]], minimum: int) -> dict[str, Any]:
    eligible = sum(min(r["clean_a"], r["clean_b"]) >= minimum for r in rows)
    return {
        "recordings": len(rows),
        "both_slots_long_enough": eligible,
        "short_or_poor_quality_pairs": len(rows) - eligible,
        "counts": {
            key: int(sum(row[key] for row in rows))
            for key in (
                "samples",
                "epochs",
                "timing_failures",
                "rail_failures",
                "missing_channel_samples",
                "clean_a",
                "clean_b",
                "rejected_epochs",
            )
        },
        "ranges": {
            key: [min(row[key] for row in rows), max(row[key] for row in rows)]
            for key in (
                "recorded_seconds",
                "elapsed_seconds",
                "maximum_gap_seconds",
                "clean_a",
                "clean_b",
            )
        },
    }


def _study(profile: ModuleType | None, extended: bool) -> dict[str, Any]:
    dated = visits()
    sources = {pin.file: pin for pin, _ in dated}
    quality: dict[str, list[dict[str, float | int]]] = {"enroll": [], "return": []}

    def read(pin: Pin) -> Capture:
        capture = load(pin, extended)
        group = "enroll" if pin.file.endswith("_Lab1.bin") else "return"
        quality[group].append(capture.counts(extended))
        return capture

    result = {}
    minimum = 24 if profile is None else profile.MIN_CLEAN
    if profile is None:
        for pin, _ in dated:
            read(pin)
    else:
        from ml.eval import wearable_dates as study

        records = [
            study.Recording(pin.person, stamp + timedelta(seconds=START), pin.file)
            for pin, stamp in dated
        ]
        result = study.evaluate(
            records, lambda row: read(sources[row.source]).readings(extended), profile
        )

    days = Counter((b.date() - a.date()).days for (_, a), (_, b) in itertools.batched(dated, 2))
    result["dataset"] = "UNIVERSE Muse S · Zenodo 10371068"
    result["acquisition"] = {
        "manifest_sha256": sha256(MANIFEST.read_bytes()).hexdigest(),
        "reader_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "calendar_day_gaps": dict(sorted(days.items())),
        "start_second": START,
        "end_exclusive": "end of pinned ZIP prefix" if extended else STOP,
        "split": "median clean epoch" if extended else "midpoint before quality checks",
        "minimum_per_slot": minimum,
        "maximum_clock_error_seconds": MAX_GAP,
        "offset_microvolts": 825,
        "people_with_sufficient_signal_on_both_dates": sum(
            min(a["clean_a"], a["clean_b"], b["clean_a"], b["clean_b"]) >= minimum
            for a, b in zip(quality["enroll"], quality["return"], strict=True)
        ),
        "quality": {group: _summary(rows, minimum) for group, rows in quality.items()},
    }
    return result


def audit(*, extended: bool = False) -> dict[str, Any]:
    """Read acquisition and signal quality only. No model fitting or identity checks."""
    return _study(None, extended)


def evaluate(profile: ModuleType | None = None, *, extended: bool = False) -> dict[str, Any]:
    """Enroll only on Lab1, then verify offline challenges on Lab2 with the chosen profile."""
    if profile is None:
        from noha import muse_v4_2

        profile = muse_v4_2
    return _study(profile, extended)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--download", action="store_true", help="Fetch pinned Zenodo ranges")
    action.add_argument(
        "--evaluate", action="store_true", help="Run local v4.2 signature tests"
    )
    parser.add_argument("--extended", action="store_true", help="Use the secondary protocol")
    args = parser.parse_args()
    if args.download:
        download()
    elif args.evaluate:
        from ml.eval.wearable_dates import wrong_person_signed

        report = evaluate(extended=args.extended)
        print(json.dumps(report, indent=2))
        if wrong_person_signed(report):
            raise SystemExit("A wrong-person signature verified.")
    else:
        print(json.dumps(audit(extended=args.extended), indent=2))
