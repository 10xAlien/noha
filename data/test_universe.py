"""Exercise the range reader and acquisition protocol on small local fixtures."""

import struct
import zlib
from dataclasses import replace
from datetime import datetime, timedelta
from hashlib import sha256
from io import BytesIO
from unittest.mock import Mock

import numpy as np
import pytest

from data import universe as u

BASE = datetime(2023, 6, 1, 9)
HEADER = b"TimeStamp,Alpha_AF7,RAW_TP9,RAW_AF7,RAW_AF8,RAW_TP10,Elements\n"


def _row(offset, values="835,810,840,827", base=BASE):
    time = (base + timedelta(seconds=offset)).isoformat()
    return f"{time},-0.5,{values},\n".encode()


def _compressed(*rows):
    stream = zlib.compressobj(wbits=-15)
    return stream.compress(HEADER + b"".join(rows)) + stream.flush()


def _prefix():
    pin = u.manifest()[0]
    header = bytearray(30)
    struct.pack_into("<4sHHH", header, 0, b"PK\x03\x04", 20, 0, 8)
    struct.pack_into("<HH", header, 26, len(pin.member), 0)
    raw = bytes(header) + pin.member + _compressed(_row(0), _row(60))
    return replace(pin, size=len(raw), sha256=sha256(raw).hexdigest()), raw


def test_archive_roster_and_ranges_are_frozen():
    pins = u.manifest()
    assert [p.person for p in pins[::2]] == [p.person for p in pins[1::2]]
    assert len(pins) == 44 and len({p.person for p in pins}) == 22
    assert not {"UN_112", "UN_120"}.intersection(p.person for p in pins)
    assert all(p.size == 6 * 1024 * 1024 for p in pins)
    assert pins[-1].member == b"UNIVERSE/UN_124/Lab2/Raw/Muse/Muse.csv"


def test_cache_checks_digest_and_member_before_decompression(tmp_path, monkeypatch):
    pin, raw = _prefix()
    monkeypatch.setattr(u, "CACHE", tmp_path)
    monkeypatch.setattr(u, "urlopen", Mock(side_effect=AssertionError))
    monkeypatch.setattr(zlib, "decompressobj", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError, match="Missing"):
        u.load(pin)
    path = tmp_path / pin.file
    path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    with pytest.raises(ValueError, match="checksum"):
        u.load(pin)
    other = raw.replace(b"/Lab1/", b"/Lab2/")
    path.write_bytes(other)
    with pytest.raises(ValueError, match="member name"):
        u.load(replace(pin, sha256=sha256(other).hexdigest()))


@pytest.mark.parametrize("valid", [True, False])
def test_explicit_download_limits_and_checks_the_requested_range(tmp_path, monkeypatch, valid):
    pin, raw = _prefix()
    monkeypatch.setattr(u, "CACHE", tmp_path)
    monkeypatch.setattr(u, "manifest", lambda: [pin])
    span = f"{pin.start}-{pin.start + pin.size - 1}"

    def fake(request, timeout):
        assert timeout > 0
        assert request.full_url == u.URL.format(archive=pin.archive)
        assert request.get_header("Range") == f"bytes={span}"
        response = BytesIO(raw)
        response.status = 206
        response.geturl = lambda: request.full_url
        count = u.ARCHIVES[pin.archive] if valid else 1
        response.headers = {"Content-Range": f"bytes {span}/{count}"}
        return response

    monkeypatch.setattr(u, "urlopen", fake)
    if valid:
        u.download()
        assert (tmp_path / pin.file).read_bytes() == raw
    else:
        with pytest.raises(ValueError, match="range"):
            u.download()
        assert not (tmp_path / pin.file).exists()


def test_fixed_interval_marker_filter_order_and_conversion():
    payload = _compressed(
        _row(0),
        _row(59.999),
        _row(60),
        _row(60.01, ",,,"),
        _row(60.02, "801,802,803,804"),
        _row(539.999),
        _row(540),
        _row(541),
        b"2023-06-01 09:30:00,partial",
    )
    primary = u._capture(payload)
    assert primary.start == BASE + timedelta(seconds=60)
    assert primary.volts.shape == (4, 3)
    np.testing.assert_allclose(primary.volts[:, 0] * 1e6, [-15, 15, 10, 2])
    np.testing.assert_allclose(primary.volts[:, 1] * 1e6, [-23, -22, -24, -21])
    assert u._capture(payload, extended=True).volts.shape == (4, 5)


def test_bad_clock_and_midnight_stop_capture():
    with pytest.raises(ValueError, match="reversed"):
        u._capture(_compressed(_row(0), _row(63), _row(62)))
    late = BASE.replace(hour=23, minute=59)
    with pytest.raises(ValueError, match="midnight"):
        u._capture(_compressed(_row(0, base=late), _row(61, base=late)))


def test_gaps_partial_samples_and_saturation_block_epochs_without_bridging():
    rows = [_row(0)]
    rng = np.random.default_rng(27)
    for i, values in enumerate(rng.integers(790, 860, size=(6 * 1024, 4))):
        fields = list(map(str, values))
        if i == 100:
            fields[0] = "0"
        if i == 1124:
            fields[2] = "1650"
        if i == 3200:
            fields[1] = ""
        rows.append(_row(60 + i / 256 + int(i >= 2200), ",".join(fields)))
    capture = u._capture(_compressed(*rows))
    counts = capture.counts()
    assert counts["samples"] == 6144 and counts["epochs"] == 6
    assert counts["timing_failures"] == 1 and counts["rail_failures"] == 2
    assert counts["missing_channel_samples"] == 1 and counts["rejected_epochs"] == 4
    assert (counts["clean_a"], counts["clean_b"]) == (0, 2)
    assert np.isfinite(capture.readings(False)).all()
    extended = capture.counts(True)
    assert (extended["clean_a"], extended["clean_b"]) == (1, 1)
    np.testing.assert_array_equal(capture.readings(True), capture.volts[:, -2048:])


def test_two_lab_folders_on_one_calendar_date_do_not_count(monkeypatch):
    pair = u.manifest()[:2]
    monkeypatch.setattr(u, "manifest", lambda: pair)
    monkeypatch.setattr(u, "_local", lambda _: _compressed(_row(0)))
    with pytest.raises(ValueError, match="distinct chronological"):
        u.visits()
