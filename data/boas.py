"""Load independent wearable nights with consensus stages from OpenNeuro ds005555."""

import csv
from pathlib import Path

import numpy as np

from data.sleep_cassette import checked_file

SOURCE = "https://s3.amazonaws.com/openneuro.org/ds005555/"
CACHE = Path(__file__).parent / "cache" / "boas"
MANIFEST = Path(__file__).with_suffix(".sha256")
HASHES = {
    filename: digest
    for digest, filename in (line.split() for line in MANIFEST.read_text().splitlines())
}
TRAIN = (1, 5, 7, 9, 10, 12, 15, 16, 19)
CALIBRATE = (27, 28, 29, 109, 115, 120, 127, 128, 3, 4, 6, 8)
EVALUATE = (30, 31, 32, 33, 34, 37, 38, 39)


def verified(name: str, *, download: bool = False) -> Path:
    prefix = "" if name == "participants.tsv" else name.split("_")[0] + "/eeg/"
    return checked_file(
        CACHE / name, SOURCE + prefix + name, HASHES[name], 160_000_000, download=download
    )


def check_split() -> None:
    """Separate people by pid, since several participants recorded more than one night."""
    with verified("participants.tsv").open(newline="") as stream:
        participants = {
            row["participant_id"]: row["pid"] for row in csv.DictReader(stream, delimiter="\t")
        }
    nights = (*TRAIN, *CALIBRATE, *EVALUATE)
    if len({participants[f"sub-{n}"] for n in nights}) != len(nights):
        raise ValueError("Repeated BOAS participant")


def load(night: int) -> tuple[np.ndarray, np.ndarray]:
    """Use only the simultaneous headband EEG and the PSG experts' stage_hum labels."""
    import mne
    from scipy.signal import resample_poly

    prefix = f"sub-{night}_task-Sleep_acq-"
    table = np.genfromtxt(
        verified(prefix + "psg_events.tsv"),
        delimiter="\t",
        names=True,
        usecols=("onset", "duration", "begsample", "endsample", "stage_hum"),
    )
    size = 256 * 30
    idx = np.arange(len(table))
    if (
        not np.array_equal(table["onset"], 30 * idx)
        or not np.all(table["duration"] == 30)
        or not np.array_equal(table["begsample"], idx * size + 1)
        or not np.array_equal(table["endsample"], (idx + 1) * size)
        or not np.isin(table["stage_hum"], [0, 1, 2, 3, 4, 8]).all()
    ):
        raise ValueError("Unexpected BOAS scoring grid")
    names = ["HB_1", "HB_2"]
    with mne.io.read_raw_edf(
        verified(prefix + "headband_eeg.edf"), include=names, verbose="ERROR"
    ) as stream:
        if (
            stream.ch_names != names
            or stream.info["sfreq"] != 256
            or stream.n_times < len(idx) * size
        ):
            raise ValueError("Unexpected BOAS montage, length or rate")
        raw = stream.get_data(stop=len(idx) * size)

    # Match the live adapter's independent half-second resampling without bridging gaps.
    samples = resample_poly(raw.reshape(2, -1, 128), 5, 8, axis=-1, padtype="line")
    data = samples.reshape(2, -1, 30 * 160).transpose(1, 0, 2)
    labels = table["stage_hum"].astype(int)
    return data, np.where(labels == 8, -1, np.minimum(labels, 2))


if __name__ == "__main__":
    for filename in HASHES:
        print("Verified", verified(filename, download=True).name, flush=True)
    check_split()
