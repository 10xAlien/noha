"""Source verification and native rest extraction. The fixtures never access the network."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

import numpy as np
import pytest

from data import ahn


def _edf(n: int = 6) -> bytes:
    header = bytearray(b" " * 256)
    header[184:192] = str(256 * (n + 1)).encode().ljust(8)
    header[192:197] = b"EDF+C"
    header[236:244] = b"184     "
    header[244:252] = b"1       "
    header[252:256] = str(n).encode().ljust(4)
    labels = ["TP9", "AF7", "AF8", "TP10", "Right AUX"] + ["Timestamp"] * (n - 6)
    for width, values in (
        (16, labels + ["EDF Annotations"]),
        (80, [""] * n),
        (8, [""] * n),
        (8, ["-16384"] * n),
        (8, ["16383.5"] * n),
        (8, ["-32768"] * n),
        (8, ["32767"] * n),
        (80, [""] * n),
        (8, ["256"] * (n - 1) + ["57"]),
        (32, [""] * n),
    ):
        for value in values:
            header.extend(value.encode().ljust(width))
    data = np.zeros((184, (n - 1) * 256 + 57), dtype="<i2")
    data[:, :1024] = (
        2 * np.arange(184)[:, None]
        + 20 * np.repeat(np.arange(4), 256)
        + 2 * (np.arange(1024) % 16)
    )
    # The central task and guard periods are outside both rest windows.
    data[:3, :1024] = data[59:126, :1024] = data[182:, :1024] = 32000
    data[3, 0] = 3000
    for i, (time, code) in enumerate(((1, 0), (61, 1), (124, 3), (184, 4))):
        event = f"+{time}\x150\x14OVTK_StimulationId_Number_{code:02d}\x14".encode()
        data[i, -57:] = np.frombuffer(event.ljust(114, b"\0"), dtype="<i2")
    return bytes(header) + data.tobytes()


@pytest.mark.parametrize("n", [6, 8])
def test_rest_timing_calibration_and_channel_order(n):
    raw = _edf(n)
    x = ahn._rest(raw)
    assert x.shape == (28, 4, 1024)
    starts = np.r_[3:59:4, 126:182:4]
    expected = starts[:, None] + [10, 20, 0, 30]
    np.testing.assert_allclose(x[:, :, 16] * 1e6, expected)
    np.testing.assert_allclose(x[:, :, -1] * 1e6, expected + 3 + 15)
    with pytest.raises(ValueError, match="intervals"):
        ahn._rest(raw.replace(b"+124", b"+112"))
    with pytest.raises(ValueError, match="channels"):
        ahn._rest(raw.replace(b"TP10", b"AUX1"))


def _single_source(monkeypatch, tmp_path: Path) -> bytes:
    raw = _edf()
    buf = BytesIO()
    member = "sourcedata/sub-01/sub-01_task-BT_acq-Muse2_eeg.edf"
    with ZipFile(buf, "w") as z:
        z.writestr(member, raw, compress_type=ZIP_DEFLATED)
        z.writestr("other", bytes(2048), compress_type=ZIP_STORED)
    full = buf.getvalue()
    with ZipFile(BytesIO(full[-1024:])) as z:
        info = z.getinfo(member)
    monkeypatch.setattr(ahn, "CACHE", tmp_path / "ahn")
    monkeypatch.setattr(ahn, "TAIL", 1024)
    monkeypatch.setattr(ahn, "SIZE", len(full))
    monkeypatch.setattr(ahn, "_index", lambda: {(1, "BT"): info})
    monkeypatch.setattr(ahn, "_range", lambda start, count: full[start : start + count])
    rows = f"{sha256(raw).hexdigest()}  01-BT.edf\n".encode()
    monkeypatch.setattr(ahn, "MANIFEST_SHA256", sha256(rows).hexdigest())
    return raw


def test_private_cache_and_all_channel_quality(monkeypatch, tmp_path):
    raw = _single_source(monkeypatch, tmp_path)
    with pytest.raises(FileNotFoundError, match="download"):
        ahn.catalog()
    ahn.download()
    assert ahn.catalog() == {(1, "BT"): sha256(raw).hexdigest()}
    path = ahn.CACHE / "01-BT.edf"
    assert path.read_bytes() == raw and path.stat().st_mode & 0o077 == 0
    # A single failed TP9 sample removes the entire first epoch.
    np.testing.assert_array_equal(ahn.load(1, "BT"), ahn._rest(raw)[1:])
    with pytest.raises(ValueError, match="Unknown"):
        ahn.load(True, "BT")
    with pytest.raises(ValueError, match="Unknown"):
        ahn.load(1, "../")
    path.write_bytes(raw[:-1])
    with pytest.raises(ValueError, match="checksum"):
        ahn.load(1, "BT")
    (ahn.CACHE / "sources.sha256").write_bytes(b"")
    with pytest.raises(ValueError, match="manifest"):
        ahn.catalog()


def test_bad_source_manifest_publishes_nothing(monkeypatch, tmp_path):
    _single_source(monkeypatch, tmp_path)
    monkeypatch.setattr(ahn, "MANIFEST_SHA256", "0" * 64)
    with pytest.raises(ValueError, match="manifest"):
        ahn.download()
    assert not list(ahn.CACHE.iterdir())


def test_refuse_partial_or_unbounded_download(monkeypatch):
    opener = MagicMock()
    response = opener.return_value.__enter__.return_value
    monkeypatch.setattr(ahn, "urlopen", opener)
    response.status = 200
    with pytest.raises(ValueError, match="range"):
        ahn._range(23, 5)
    response.read.assert_not_called()
    response.status = 206
    response.headers = {"Content-Range": f"bytes 23-27/{ahn.SIZE}"}
    response.read.return_value = b"1234"
    with pytest.raises(ValueError, match="Incomplete"):
        ahn._range(23, 5)
    response.read.return_value = b"12345"
    assert ahn._range(23, 5) == b"12345"


@pytest.mark.slow
def test_pinned_public_source_inventory():
    if not (ahn.CACHE / "sources.sha256").is_file():
        pytest.skip("Optional Ahn and Lee source data absent")
    entries = ahn.catalog()
    assert len(entries) == len(set(entries.values())) == 102
    assert len({p for p, _ in entries}) == 27
    assert sum(len(ahn.load(*key)) for key in entries) == 2716
