"""UNIVERSE Muse S Lab1 → Wild/Raw/1, doi:10.5281/zenodo.10371068.

Audit the local cache by default. Only --download fetches the pinned ZIP ranges.
Both visits use the extended UNIVERSE protocol, including all complete clean
epochs after the first minute. Keep participants with poor signal in the audit.
"""

import argparse
import itertools
import json
import re
from collections import Counter
from collections.abc import Iterator
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.request import Request, urlopen

from data import universe

MANIFEST = Path(__file__).with_suffix(".json")
MANIFEST_SHA256 = "39f410af1fd445bcf6612e56d8372769a861d785f4b0b7f09eadd8edd3337075"
CACHE = Path(__file__).parent / "cache" / "universe_wild"
PEOPLE = tuple(i for i in range(101, 125) if i not in (103, 120))


class Pin(universe.Pin):
    @property
    def member(self) -> bytes:
        if self.file.endswith("_Wild.bin"):
            return f"UNIVERSE/{self.person}/Wild/Raw/1/Muse/Muse.csv".encode()
        return super().member


def manifest() -> list[Pin]:
    """The extra prefixes cover 22 Wild visits and the Lab1 visit absent from the lab study."""
    encoded = MANIFEST.read_bytes()
    if sha256(encoded).hexdigest() != MANIFEST_SHA256:
        raise ValueError("UNIVERSE Wild source manifest checksum mismatch")
    pins = [Pin(**row) for row in json.loads(encoded)]
    expected = sorted([f"UN_{i}_Wild.bin" for i in PEOPLE] + ["UN_112_Lab1.bin"])
    if [p.file for p in pins] != expected:
        raise ValueError("Unexpected UNIVERSE Wild sources or order")
    for pin in pins:
        archive = tuple(universe.ARCHIVES)[0 if int(pin.person[3:]) < 113 else 1]
        # The UN_111 member is shorter than the standard six MiB prefix.
        size = 5_723_270 if pin.file == "UN_111_Wild.bin" else universe.SIZE
        if (
            pin.archive != archive
            or type(pin.start) is not int
            or not 0 <= pin.start <= universe.ARCHIVES[archive] - size
            or type(pin.size) is not int
            or pin.size != size
            or not isinstance(pin.sha256, str)
            or not re.fullmatch("[0-9a-f]{64}", pin.sha256)
        ):
            raise ValueError("Invalid UNIVERSE Wild range or checksum")
    combined = universe.manifest() + pins
    if len({p.sha256 for p in combined}) != len(combined):
        raise ValueError("Repeated UNIVERSE prefix checksum")
    for archive in universe.ARCHIVES:
        spans = sorted((p.start, p.start + p.size) for p in combined if p.archive == archive)
        if any(end > start for (_, end), (start, _) in itertools.pairwise(spans)):
            raise ValueError("Overlapping UNIVERSE ZIP prefixes")
    return pins


def _sources() -> Iterator[tuple[int, universe.Pin, Pin]]:
    extra = {pin.file: pin for pin in manifest()}
    labs = {pin.file: pin for pin in universe.manifest()}
    labs["UN_112_Lab1.bin"] = extra["UN_112_Lab1.bin"]
    for person in PEOPLE:
        yield person, labs[f"UN_{person}_Lab1.bin"], extra[f"UN_{person}_Wild.bin"]


def _path(pin: universe.Pin) -> Path:
    # Lab1 prefixes shared with the two-lab protocol stay in their existing cache.
    cache = CACHE if isinstance(pin, Pin) else universe.CACHE
    path = cache / pin.file
    if (
        not re.fullmatch(r"UN_1[0-9]{2}_(Lab1|Wild)\.bin", pin.file)
        or cache.parent.is_symlink()
        or cache.is_symlink()
        or path.is_symlink()
    ):
        raise ValueError("Unsafe UNIVERSE cache path")
    return path


def _local(pin: universe.Pin) -> bytes:
    path = _path(pin)
    if not path.is_file() or path.stat().st_size != pin.size:
        raise ValueError(f"Missing or incomplete UNIVERSE prefix {pin.file}")
    return universe._payload(pin, path.read_bytes())


def _fetch(pin: universe.Pin) -> None:
    dest = _path(pin)
    if dest.exists():
        _local(pin)
        return
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    span = f"{pin.start}-{pin.start + pin.size - 1}"
    request = Request(
        universe.URL.format(archive=pin.archive),
        headers={"Range": f"bytes={span}", "Accept-Encoding": "identity"},
    )
    with urlopen(request, timeout=120) as response:
        if (
            response.status != 206
            or not response.geturl().startswith("https://")
            or response.headers.get("Content-Range")
            != f"bytes {span}/{universe.ARCHIVES[pin.archive]}"
        ):
            raise ValueError("Unexpected Zenodo byte range")
        raw = response.read(pin.size + 1)
    universe._payload(pin, raw)
    with TemporaryDirectory(dir=dest.parent) as temp:
        stage = Path(temp) / pin.file
        stage.write_bytes(raw)
        stage.chmod(0o600)
        dest.hardlink_to(stage)


def download() -> None:
    """Fetch only the Lab1 and Wild prefixes needed for this study."""
    for _, lab, wild in _sources():
        _fetch(lab)
        _fetch(wild)


def pairs() -> Iterator[tuple[int, int, universe.Capture, universe.Capture]]:
    """Yield participant, calendar gap, Lab1 and Wild in ascending participant order."""
    for person, first, second in _sources():
        lab = universe._capture(_local(first), extended=True)
        wild = universe._capture(_local(second), extended=True)
        gap = (wild.start.date() - lab.start.date()).days
        if gap <= 0:
            raise ValueError("Expected a Wild visit on a later calendar date than Lab1")
        yield person, gap, lab, wild


def audit() -> dict[str, Any]:
    """Summarize signal quality and dates without identity scores."""
    minimum = 24
    days: Counter[int] = Counter()
    quality: dict[str, list[dict[str, float | int]]] = {"lab1": [], "wild": []}
    sufficient = 0
    for _, gap, lab, wild in pairs():
        days[gap] += 1
        a, b = lab.counts(extended=True), wild.counts(extended=True)
        quality["lab1"].append(a)
        quality["wild"].append(b)
        sufficient += min(a["clean_a"], a["clean_b"], b["clean_a"], b["clean_b"]) >= minimum
    return {
        "dataset": "UNIVERSE Muse S · Lab1 to Wild/Raw/1 · Zenodo 10371068",
        "acquisition": {
            "manifest_sha256": MANIFEST_SHA256,
            "lab_manifest_sha256": universe.MANIFEST_SHA256,
            "calendar_day_gaps": dict(sorted(days.items())),
            "start_second": universe.START,
            "end_exclusive": "end of pinned ZIP prefix",
            "split": "median clean epoch",
            "minimum_per_slot": minimum,
            "people_with_sufficient_signal_on_both_dates": sufficient,
            "quality": {k: universe._summary(rows, minimum) for k, rows in quality.items()},
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--download", action="store_true", help="Fetch pinned Zenodo ranges")
    if parser.parse_args().download:
        download()
    else:
        print(json.dumps(audit(), indent=2))
