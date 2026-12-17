"""Synthetic checks for native Muse v3 capture and the original grid."""

from contextlib import contextmanager
from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np
import pytest

from data import muse, muse_capture


def _source(monkeypatch, *, clip: bool):
    # The ramp and different frequencies identify source rows and channel order.
    t = np.arange(24 * muse.SAMPLES + muse.HZ // 2) / muse.HZ
    uv = t[:, None] + 10 * np.sin(2 * np.pi * t[:, None] * np.arange(8, 12))
    if clip:
        uv[0, 0] = 999
    csv = BytesIO()
    csv.write(b"timestamps,TP9,AF7,AF8,TP10,marker\n")
    np.savetxt(csv, np.column_stack((t, uv[:, [2, 0, 1, 3]], np.zeros_like(t))), delimiter=",")
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr("EEG.csv", csv.getvalue())

    @contextmanager
    def source():
        with ZipFile(data) as archive:
            yield archive, ((SimpleNamespace(path="EEG.csv"),),)

    monkeypatch.setattr(muse, "_source", source)
    monkeypatch.setattr(muse_capture, "_source", source)
    return uv * 1e-6


def test_fixed_readings_win_at_twelve_per_set(monkeypatch):
    _source(monkeypatch, clip=False)
    monkeypatch.setattr(
        muse_capture, "_capture", lambda *_: pytest.fail("Unexpected recapture")
    )
    expected = muse.load(1, 1)
    assert tuple(map(len, expected)) == (12, 12)
    for got, original in zip(muse_capture.load(1, 1), expected, strict=True):
        np.testing.assert_array_equal(got, original)
    with pytest.raises(ValueError, match="visit"):
        muse_capture.load(1, 2)


def test_short_a_replaces_both_sets_with_disjoint_native_epochs(monkeypatch):
    raw = _source(monkeypatch, clip=True)
    assert tuple(map(len, muse.load(1, 1))) == (11, 12)
    a, b = muse_capture.load(1, 1)
    # Only the first half-second is skipped. Every remaining row occurs once.
    expected = raw[muse.HZ // 2 :].reshape(24, muse.SAMPLES, 4).transpose(0, 2, 1)
    np.testing.assert_array_equal(a, expected[::2])
    np.testing.assert_array_equal(b, expected[1::2])
    assert not np.shares_memory(a, b)


@pytest.mark.parametrize("sign", [-1, 1])
def test_capture_rechecks_jumps_and_elapsed_time(sign):
    t = np.arange(muse.SAMPLES + muse.HZ // 2) / muse.HZ
    volts = np.tile(10e-6 * np.sin(2 * np.pi * 10 * t), (4, 1))
    jumped = t.copy()
    jumped[90:] += sign * 0.5
    a, b = muse_capture._capture(jumped, volts)
    np.testing.assert_array_equal(a[0], volts[:, muse.HZ // 2 :])
    assert (len(a), len(b)) == (1, 0)
    drift = t * (1 + sign * 0.02)
    assert all(x.shape == (0, 4, muse.SAMPLES) for x in muse_capture._capture(drift, volts))


def test_capture_keeps_short_readings_and_rejects_lost_contact():
    t = np.arange(95 * muse.HZ) / muse.HZ
    volts = np.tile(10e-6 * np.sin(2 * np.pi * 10 * t), (4, 1))
    assert tuple(map(len, muse_capture._capture(t, volts))) == (12, 11)
    volts[3] = 0
    assert tuple(map(len, muse_capture._capture(t, volts))) == (0, 0)
