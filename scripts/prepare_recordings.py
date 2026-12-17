"""Import two dated visits from trusted local EEG files for the offline replay vault."""

import argparse
import json
import os
from datetime import date
from hashlib import sha256
from importlib import import_module
from pathlib import Path

import numpy as np
from noha.encoder import SAMPLE_RATE, Matrix
from noha.recordings import RecordingsError, _distinct  # pyright: ignore[reportPrivateUsage]

from data.visits import CHANNELS

_SCALE = {"V": 1.0, "mV": 1e-3, "uV": 1e-6}
_ROOT = Path(__file__).resolve().parents[1]


def _csv(path: Path, rate: int | None, units: str | None) -> tuple[Matrix, int]:
    if rate is None or units not in _SCALE or not 128 <= rate <= 1024:
        raise ValueError("Declare --csv-rate (128–1024 Hz) and --csv-units (V, mV, uV).")
    with path.open(encoding="utf-8-sig") as source:
        if tuple(source.readline().strip().split(",")) != CHANNELS:
            raise ValueError("CSV header must be AF7,AF8,TP9,TP10.")
        values = np.loadtxt(source, delimiter=",", max_rows=120 * rate, comments=None)
    return values.T * _SCALE[units], rate


def _mne(path: Path) -> tuple[Matrix, int]:
    read_raw = import_module("mne.io").read_raw
    with read_raw(path, preload=False, verbose=False) as raw:
        rate = float(raw.info["sfreq"])
        if not rate.is_integer() or not 128 <= rate <= 1024:
            raise ValueError("Use a whole-number sample rate of 128–1024 Hz.")
        names = [
            name.strip().upper().removeprefix("EEG ").removeprefix("EEG_")
            for name in raw.ch_names
        ]
        if any(names.count(ch) != 1 for ch in CHANNELS):
            raise ValueError("Expected one AF7, AF8, TP9 and TP10 channel.")
        picks = [names.index(ch) for ch in CHANNELS]
        if any(raw.ch_names[i] in raw.info["bads"] for i in picks):
            raise ValueError("A selected channel is marked as bad.")
        if raw.get_channel_types(picks=picks) != ["eeg"] * 4:
            raise ValueError("Selected channels must be EEG.")
        values = raw.get_data(picks=picks, stop=120 * int(rate), reject_by_annotation="NaN")
        return np.asarray(values, dtype=np.float64), int(rate)


def _signal(path: Path, rate: int | None, units: str | None) -> Matrix:
    if path.suffix.lower() == ".csv":
        values, hz = _csv(path, rate, units)
    elif path.name.lower().endswith((".edf", ".bdf", ".fif", ".fif.gz")):
        values, hz = _mne(path)
    else:
        raise ValueError("Use EDF, BDF, FIF or CSV files.")
    if (
        values.shape != (4, 120 * hz)
        or not np.isfinite(values).all()
        or np.max(np.abs(values)) >= 1e-3
    ):
        raise ValueError(
            "Check for 120 seconds of complete EEG, correct units and clean signal."
        )
    # Resample each minute independently. No filter can read across a decision boundary.
    minutes = values.reshape(4, 2, 60 * hz).transpose(1, 0, 2)
    resample_poly = import_module("scipy.signal").resample_poly
    return np.asarray(resample_poly(minutes, SAMPLE_RATE, hz, axis=-1), dtype="<f4")


def _save(path: Path, data: bytes) -> None:
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(data)


def prepare(
    output: Path, enroll: list[str], later: list[str], rate: int | None, units: str | None
) -> None:
    if date.fromisoformat(later[0]) <= date.fromisoformat(enroll[0]):
        raise ValueError("The second visit must be on a later date.")
    if output.resolve().is_relative_to(_ROOT):
        raise ValueError("Choose a new private directory outside the repository.")
    days = [
        np.stack([_signal(Path(path), rate, units) for path in visit[1:]], axis=1)
        for visit in (enroll, later)
    ]
    _distinct(days)
    manifest: dict[str, object] = {
        "format": "noha-visits-f32le-v1",
        "units": "V",
        "channels": CHANNELS,
        "rateHz": SAMPLE_RATE,
    }
    output.mkdir(mode=0o700)
    for name, args, day in zip(("enrollment", "later"), (enroll, later), days, strict=True):
        payload = day.astype("<f4", copy=False).tobytes()
        manifest[name] = {
            "day": date.fromisoformat(args[0]).isoformat(),
            "sha256": sha256(payload).hexdigest(),
        }
        _save(output / f"{name}.f32", payload)
    _save(output / "manifest.json", json.dumps(manifest).encode())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("--enroll", "--later"):
        parser.add_argument(
            flag, nargs=3, required=True, metavar=("YYYY-MM-DD", "OPEN", "CLOSED")
        )
    parser.add_argument("--output", required=True, type=Path, help="New private directory")
    parser.add_argument("--csv-rate", type=int, help="Sampling rate in Hz for CSV files")
    parser.add_argument("--csv-units", choices=_SCALE, help="Voltage unit for CSV files")
    args = parser.parse_args()
    try:
        prepare(args.output, args.enroll, args.later, args.csv_rate, args.csv_units)
    except FileExistsError:
        parser.error("Output already exists. Choose a new directory.")
    except RecordingsError as exc:
        parser.error(str(exc))
    except (OSError, ValueError, RuntimeError):
        # File parser exceptions can contain sample values, filenames or patient metadata.
        parser.error(
            "Check input files, dates, units and output permissions. See docs/RECORDINGS.md."
        )
    print("Prepared two days of EEG locally. Set NOHA_RECORDINGS to the private directory.")


if __name__ == "__main__":
    main()
