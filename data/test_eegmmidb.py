"""Offline tests use fabricated bytes and an in-memory MNE fixture."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from data import eegmmidb as eeg


def test_public_manifest() -> None:
    assert set(eeg.HASHES) == {
        f"S{s:03}/S{s:03}R{run:02}.edf" for s in range(1, 110) for run in (1, 2)
    } | {"S001/S001R03.edf", "S002/S002R03.edf"}
    assert all(len(bytes.fromhex(value)) == 32 for value in eeg.HASHES.values())


def test_normalizes_channel_labels() -> None:
    assert eeg.channel_order(["T10.", "AF8", "O1", "T9..", "Af7. "]) == [4, 1, 3, 0]
    with pytest.raises(ValueError, match="T9"):
        eeg.channel_order(["Af7.", "Af8.", "TP9", "TP10"])
    with pytest.raises(ValueError, match="AF7"):
        eeg.channel_order([*eeg.CHANNELS, "Af7."])


@pytest.mark.parametrize("subject,run", [(0, 1), (110, 1), (1, 0), (3, 3)])
def test_reject_unlisted_input(tmp_path: Path, subject: int, run: int) -> None:
    with pytest.raises(ValueError, match="subject"):
        eeg.prepare(subject, run, tmp_path)
    assert not list(tmp_path.iterdir())


def test_bad_download_never_published(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fetch = Mock(return_value=BytesIO(b"error page"))
    monkeypatch.setattr(eeg, "urlopen", fetch)
    with pytest.raises(ValueError, match="Checksum"):
        eeg.prepare(1, 1, tmp_path)
    fetch.assert_called_once_with(eeg.BASE_URL + "S001/S001R01.edf", timeout=45)
    assert not list(tmp_path.iterdir())


def test_fif_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    mne = pytest.importorskip("mne")
    import numpy as np

    labels = ["T10.", "Af8.", "T9..", "Af7.", "Fp1."]
    samples = np.arange(800).reshape(5, 160) * 1e-6

    def fixture(*args, **kwargs):
        info = mne.create_info(labels, 160, "eeg")
        info["subject_info"] = {"first_name": "Example"}
        return mne.io.RawArray(samples, info, verbose=False)

    monkeypatch.setattr(mne.io, "read_raw_edf", fixture)
    monkeypatch.setitem(eeg.HASHES, "S001/S001R01.edf", sha256(b"fixture").hexdigest())
    fetch = Mock(side_effect=lambda *a, **kw: BytesIO(b"fixture"))
    monkeypatch.setattr(eeg, "urlopen", fetch)
    path = eeg.prepare(1, 1, tmp_path)
    assert path.name == "S001R01_raw.fif"
    np.testing.assert_allclose(eeg.load_replay(tmp_path), samples[[3, 1, 2, 0]])
    assert path.stat().st_mode & 0o077 == 0
    with mne.io.read_raw_fif(path, verbose=False) as replay:
        assert replay.ch_names == list(eeg.CHANNELS)
        assert replay.info["sfreq"] == 160
        assert replay.info["subject_info"] is None
        assert replay.info["meas_date"] is None
        assert "REPLAYED" in replay.info["description"]
        np.testing.assert_allclose(replay.get_data(), samples[[3, 1, 2, 0]])

    eeg.prepare(1, 1, tmp_path)
    fetch.assert_called_once()
    (tmp_path / "S001R01.edf").write_bytes(b"corrupt")
    eeg.prepare(1, 1, tmp_path)
    assert fetch.call_count == 2
