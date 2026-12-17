"""A complete original grid is immutable. Partial pairs are replaced together."""

from io import BytesIO
from zipfile import ZipFile

import numpy as np
import pytest

from data import muse, muse_capture, muse_single


@pytest.mark.parametrize("clipped", [False, True])
def test_scan_at_the_single_day_floor(monkeypatch, clipped):
    width = muse_single.MIN_CLEAN
    n = 2 * width * muse.SAMPLES + muse.HZ // 2
    t = np.arange(n) / muse.HZ
    uv = t[:, None] + 10 * np.sin(2 * np.pi * t[:, None] * np.arange(8, 12))
    if clipped:
        uv[0, 0] = 999
    else:
        monkeypatch.setattr(muse_capture, "_capture", lambda *_: pytest.fail("Second grid"))
    csv = BytesIO()
    csv.write(b"timestamps,TP9,AF7,AF8,TP10,marker\n")
    np.savetxt(csv, np.column_stack((t, uv[:, [2, 0, 1, 3]], np.zeros_like(t))), delimiter=",")
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr("EEG.csv", csv.getvalue())
    with ZipFile(data) as archive:
        original = muse_capture._read(archive, "EEG.csv")
        assert tuple(map(len, original)) == (width - int(clipped), width)
        a, b = muse_single.read(archive, "EEG.csv")
    # One contaminated sample displaces the entire pair by exactly half a second.
    start = muse.HZ // 2 if clipped else 0
    clean = uv[start : start + width * 2 * muse.SAMPLES] * 1e-6
    epochs = clean.reshape(2 * width, muse.SAMPLES, 4).transpose(0, 2, 1)
    np.testing.assert_array_equal(a, epochs[::2])
    np.testing.assert_array_equal(b, epochs[1::2])
    assert not np.shares_memory(a, b)
