"""Verify the first night of 40 participants from Sleep-EDF Expanded 1.0.0."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import numpy as np

CACHE = Path(__file__).parent / "cache" / "sleep-cassette"
SOURCE = "https://physionet-open.s3.amazonaws.com/sleep-edfx/1.0.0/sleep-cassette/"
MANIFEST = Path(__file__).with_suffix(".sha256")
HASHES = {
    filename: digest
    for digest, filename in (line.split() for line in MANIFEST.read_text().splitlines())
}
MAX_BYTES = 64_000_000
RATE = 100
LABELS = {"W": 0, "1": 1, "2": 2, "3": 2, "4": 2, "R": 2}


def checked_file(
    target: Path, source: str, expected: str, limit: int, *, download: bool
) -> Path:
    if (
        target.is_file()
        and not target.is_symlink()
        and target.stat().st_size <= limit
        and sha256(target.read_bytes()).hexdigest() == expected
    ):
        return target
    if not download:
        raise ValueError(
            f"Missing or changed {target.name}. Run the dataset preparation command."
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(source, timeout=180) as response:
        raw = response.read(limit + 1)
    if len(raw) > limit or sha256(raw).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {target.name}")
    with TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory) / target.name
        staged.write_bytes(raw)
        staged.replace(target)
    return target


def verified(name: str, *, download: bool) -> Path:
    return checked_file(CACHE / name, SOURCE + name, HASHES[name], MAX_BYTES, download=download)


def load(subject: int) -> tuple[np.ndarray, np.ndarray]:
    """Return complete, consecutively numbered epochs in volts. -1 marks unscored time."""
    import mne

    psg, scores = sorted(name for name in HASHES if name.startswith(f"SC4{subject:02d}1"))
    channels = ["EEG Fpz-Cz", "EEG Pz-Oz"]
    with mne.io.read_raw_edf(
        verified(psg, download=False), include=channels, verbose="ERROR"
    ) as recording:
        if recording.info["sfreq"] != RATE or recording.ch_names != channels:
            raise ValueError("Unexpected Sleep-EDF montage or sampling rate")
        data = recording.get_data()
    annotations = mne.read_annotations(verified(scores, download=False))
    size = 30 * RATE
    epochs = data[:, : (data.shape[1] // size) * size].reshape(2, -1, size).transpose(1, 0, 2)
    labels = np.full(len(epochs), -1, dtype=int)
    for onset, duration, name in zip(
        annotations.onset, annotations.duration, annotations.description, strict=True
    ):
        if onset < 0 or duration <= 0 or onset % 30 or duration % 30:
            raise ValueError("Unexpected Sleep-EDF epoch boundary")
        labels[int(onset / 30) : int((onset + duration) / 30)] = LABELS.get(
            name.removeprefix("Sleep stage "), -1
        )
    return epochs, labels


if __name__ == "__main__":
    for filename in HASHES:
        print("Verified", verified(filename, download=True).name, flush=True)
