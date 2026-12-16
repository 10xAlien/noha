"""Prepare public EEGMMIDB baselines or isolated demo blink source runs."""

import argparse
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import numpy as np
from numpy.typing import NDArray

CACHE = Path(__file__).parent / "cache" / "eegmmidb"
BASE_URL = "https://physionet.org/files/eegmmidb/1.0.0/"
SAMPLE_RATE = 160
CHANNELS = ("AF7", "AF8", "T9", "T10")
# Protocol positions only. Retain physical labels in FIF and during analysis.
DISPLAY_CHANNELS = ("AF7", "AF8", "TP9", "TP10")
RUNS = {1: "eyes open", 2: "eyes closed", 3: "hand movement, replay blink source"}
MAX_BYTES = 8 * 1024 * 1024
HASHES = {
    path: digest
    for digest, path in (
        line.split() for line in Path(__file__).with_suffix(".sha256").read_text().splitlines()
    )
}


def channel_order(labels: Sequence[str]) -> list[int]:
    """Select physical electrodes even when the EDF orders or pads them differently."""
    names = [label.strip().rstrip(".").upper() for label in labels]
    for channel in CHANNELS:
        if names.count(channel) != 1:
            raise ValueError(f"Expected exactly one {channel} channel in EEGMMIDB")
    return [names.index(channel) for channel in CHANNELS]


def _verified_source(remote: str, cache: Path, temp: Path) -> Path:
    expected = HASHES[remote]
    path = cache / Path(remote).name
    if (
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size <= MAX_BYTES
        and sha256(path.read_bytes()).hexdigest() == expected
    ):
        return path

    with urlopen(BASE_URL + remote, timeout=45) as response:
        payload = response.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES or sha256(payload).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {remote}. Check the PhysioNet release.")
    staged = temp / path.name
    staged.write_bytes(payload)
    staged.chmod(0o600)
    staged.replace(path)
    return path


def _convert(source: Path, target: Path, run: int) -> None:
    import mne

    with mne.io.read_raw_edf(source, preload=True, verbose=False) as raw:
        if raw.info["sfreq"] != SAMPLE_RATE:
            raise ValueError(f"Unexpected EEGMMIDB sampling rate in {source.name}")
        samples = raw.get_data(picks=channel_order(raw.ch_names))
    if samples.size == 0 or not np.isfinite(samples).all():
        raise ValueError(f"Invalid EEG data in {source.name}")

    # A new header prevents propagating original subject, date and annotation fields.
    info = mne.create_info(list(CHANNELS), sfreq=SAMPLE_RATE, ch_types="eeg")
    info["description"] = (
        f"REPLAYED EEGMMIDB 1.0.0, {source.stem}, {RUNS[run]}. "
        "T9/T10 stand in for TP9/TP10. https://doi.org/10.13026/C28G6P "
        "https://opendatacommons.org/licenses/by/1-0/"
    )
    replay = mne.io.RawArray(samples, info, verbose=False)
    replay.save(target, fmt="double", verbose=False)
    target.chmod(0o600)


def prepare(subject: int, run: int, cache: Path = CACHE) -> Path:
    """Rebuild FIF from a checksum-verified public EDF, reusing the local download."""
    remote = f"S{subject:03}/S{subject:03}R{run:02}.edf"
    if remote not in HASHES or run not in RUNS:
        raise ValueError("Expected subject 1–109 and run 1 or 2, or run 3 for subject 1 or 2")

    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    with TemporaryDirectory(dir=cache) as work:
        temp = Path(work)
        source = _verified_source(remote, cache, temp)
        target = temp / f"{source.stem}_raw.fif"
        _convert(source, target, run)
        return target.replace(cache / target.name)


def load_replay(cache: Path = CACHE, *, subject: int = 1, run: int = 1) -> NDArray[np.float64]:
    """Load the prepared public baseline without acquiring new data or opening a stream."""
    import mne

    stem = f"S{subject:03}R{run:02}"
    if f"S{subject:03}/{stem}.edf" not in HASHES:
        raise ValueError("Unknown EEGMMIDB recording")
    path = cache / f"{stem}_raw.fif"
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError("Missing public replay. Run make data first.")
    with mne.io.read_raw_fif(path, verbose=False) as raw:
        if (
            raw.ch_names != list(CHANNELS)
            or raw.info["sfreq"] != SAMPLE_RATE
            or not (raw.info["description"] or "").startswith(
                f"REPLAYED EEGMMIDB 1.0.0, {stem},"
            )
        ):
            raise ValueError("Unexpected recording. Rebuild the public replay with make data.")
        return np.asarray(raw.get_data(), dtype=np.float64)


def main() -> None:
    """Keep the default replay small enough for a first run."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subjects", type=int, nargs="+", default=[1, 2], help="IDs 1–109")
    parser.add_argument("--runs", type=int, choices=RUNS, nargs="+", default=[1, 2])
    args = parser.parse_args()
    for subject in args.subjects:
        for run in args.runs:
            try:
                path = prepare(subject, run)
            except (OSError, ValueError, RuntimeError) as exc:
                parser.exit(1, f"Cannot prepare S{subject:03}R{run:02} from PhysioNet. {exc}\n")
            print(f"REPLAYED • {RUNS[run]} • T9/T10 proxies for TP9/TP10 • {path.name}")


if __name__ == "__main__":
    main()
