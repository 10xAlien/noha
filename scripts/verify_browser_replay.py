"""Rebuild the shipped replay from its public recordings and compare it with the app's copy.

make verify-browser-replay never downloads anything and writes nothing to the repository.
make fetch-browser-replay fetches the recordings, 143 MB in all, and checks their SHA-256.
"""

import argparse
import json
import sys
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from os.path import relpath
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from data import boas, heroic
from scripts import browser_replay

ASSET = "public/evidence/replay-v1.json"
MANIFEST = "src/lib/browser/replay-manifest.json"
NIGHT = [name for name in boas.HASHES if name.startswith("sub-8_")]
SAME, DIFFERENT, UNCHECKED = 0, 1, 2


def missing() -> list[Path]:
    """Ask before any reader does. The HEROIC reader downloads an archive that it cannot find."""
    files = [heroic.CACHE / heroic.FILENAME, *(boas.CACHE / name for name in NIGHT)]
    return [path for path in files if not path.is_file()]


def check_sources(*, download: bool) -> None:
    """Compare every recording with its pinned SHA-256."""
    heroic.participants()
    for name in NIGHT:
        boas.verified(name, download=download)


def rebuild() -> tuple[bytes, dict[str, Any]]:
    """Run the real generator with a temporary folder in place of apps/web."""
    shipped = browser_replay.WEB
    with TemporaryDirectory() as folder:
        web = Path(folder)
        for name in (ASSET, MANIFEST):
            (web / name).parent.mkdir(parents=True)
        browser_replay.WEB = web
        try:
            with redirect_stdout(StringIO()):
                browser_replay.main()
        finally:
            browser_replay.WEB = shipped
        return (web / ASSET).read_bytes(), json.loads((web / MANIFEST).read_text())


def gap(a: list[Any], b: list[Any], unit: float = 1) -> str:
    """How far two lists of numbers are apart. Another platform may round the last digit differently."""
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return f"by up to {np.abs(x - y).max() * unit:.6f}" if x.shape == y.shape else "in length"


def compare(content: bytes, pin: dict[str, Any]) -> tuple[list[str], list[str]]:
    """What matches, in three lines, and every difference."""
    raw = (browser_replay.WEB / ASSET).read_bytes()
    manifest = json.loads((browser_replay.WEB / MANIFEST).read_text())
    shipped, rebuilt = json.loads(raw), json.loads(content)
    problems: list[str] = []

    old, new = (
        {(row["person"], row["visit"]): row for row in asset["recordings"]}
        for asset in (shipped, rebuilt)
    )
    for person, visit in sorted(old.keys() | new.keys()):
        a, b = old.get((person, visit)), new.get((person, visit))
        if a == b:
            continue
        name = f"Participant {person}, Visit {visit}"
        if a is None or b is None:
            problems.append(
                f"{name} is only in the {'rebuilt' if a is None else 'shipped'} copy"
            )
        elif a["vectors"] != b["vectors"]:
            problems.append(f"{name} differs {gap(a['vectors'], b['vectors'], 1e-6)}")
        else:
            problems.append(f"{name} differs in its day or its number of clean epochs")
    people = {person for person, _ in new}
    alike = sum(new.get(key) == row for key, row in old.items())

    pairs = shipped["wake"]["pairs"], rebuilt["wake"]["pairs"]
    awake = sum(a == b for a, b in zip(*pairs))
    if pairs[0] != pairs[1]:
        problems.append(f"The wake pairs differ {gap(*pairs)}")
    if any(shipped["wake"][key] != rebuilt["wake"][key] for key in ("start", "cutoff")):
        problems.append("The wake sample starts elsewhere or uses another threshold")

    digests = {
        "rebuilt copy": sha256(content).hexdigest(),
        "shipped file": sha256(raw).hexdigest(),
        "manifest": manifest["sha256"],
    }
    if len(set(digests.values())) > 1:
        problems.append("SHA-256: " + ", ".join(f"{k} {v}" for k, v in digests.items()))
    if pin != manifest:
        problems.append("The manifest lists other participants, visits or bytes")
    later, start = len(new) - len(people), rebuilt["wake"]["start"]
    return [
        f"HEROIC recordings  {alike} of {len(old)} match. {len(people)} people, {later} later visits",
        f"BOAS wake pairs    {awake} of {len(pairs[0])} match. Participant 8 from second {start}",
        f"Rebuilt SHA-256    {digests['rebuilt copy']}",
    ], problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="download the recordings first")
    if parser.parse_args(argv).fetch:
        check_sources(download=True)
        print(
            "The HEROIC archive and two BOAS files are in data/cache and match their SHA-256."
        )
        return SAME

    if absent := missing():
        print("Not checked. These public recordings are missing:")
        print(*(f"  {relpath(path)}" for path in absent), sep="\n")
        print("Run make fetch-browser-replay to fetch them (143 MB), then try again.")
        return UNCHECKED
    try:
        check_sources(download=False)
    except ValueError as error:
        print(f"Not checked. A recording is not the one the replay was made from: {error}")
        return UNCHECKED

    matches, problems = compare(*rebuild())
    print(*matches, sep="\n")
    if problems:
        print("The shipped replay differs from what these recordings produce:")
        print(*(f"  {problem}" for problem in problems), sep="\n")
        return DIFFERENT
    print("The app ships exactly what these recordings produce.")
    print("They were chosen because they match, so they cannot show how often a match fails.")
    return SAME


if __name__ == "__main__":
    sys.exit(main())
