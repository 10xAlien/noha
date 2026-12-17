"""Offline fixtures for the UNIVERSE Lab1 to Wild reader."""

import json
import struct
import zlib
from dataclasses import replace
from datetime import datetime, timedelta
from hashlib import sha256
from io import BytesIO
from unittest.mock import Mock

import pytest

from data import universe
from data import universe_wild as wild


def _prefix(pin, day):
    stamp = datetime(2023, 6, 1, 9) + timedelta(days=day)
    csv = b"TimeStamp,RAW_TP9,RAW_AF7,RAW_AF8,RAW_TP10,Elements\n"
    for offset in (0, 60, 541):
        time = stamp + timedelta(seconds=offset)
        csv += f"{time.isoformat()},800,810,825,830,\n".encode()
    header = bytearray(30)
    struct.pack_into("<4sHHH", header, 0, b"PK\x03\x04", 20, 0, 8)
    struct.pack_into("<HH", header, 26, len(pin.member), 0)
    raw = bytes(header) + pin.member + zlib.compress(csv, wbits=-15)
    return replace(pin, size=len(raw), sha256=sha256(raw).hexdigest()), raw


def test_wild_roster_reuses_only_the_required_lab_prefixes():
    sources = list(wild._sources())
    assert len(wild.manifest()) == 23
    assert [i for i, _, _ in sources] == [i for i in range(101, 125) if i not in (103, 120)]
    for i, lab, field in sources:
        assert lab.member == f"UNIVERSE/UN_{i}/Lab1/Raw/Muse/Muse.csv".encode()
        assert field.member == f"UNIVERSE/UN_{i}/Wild/Raw/1/Muse/Muse.csv".encode()
        assert wild._path(lab).parent == (wild.CACHE if i == 112 else universe.CACHE)
        assert wild._path(field).parent == wild.CACHE
        assert field.size == (5_723_270 if i == 111 else universe.SIZE)


@pytest.mark.parametrize(
    "change",
    [
        {"file": "../UN_101_Wild.bin"},
        {"start": -1},
        {"start": 10_215_721_272 - universe.SIZE + 1},
        {"start": universe.manifest()[0].start},
        {"archive": tuple(universe.ARCHIVES)[1]},
        {"size": universe.SIZE - 1},
        {"sha256": universe.manifest()[0].sha256},
    ],
)
def test_manifest_rejects_tampering_and_invalid_ranges(tmp_path, monkeypatch, change):
    rows = json.loads(wild.MANIFEST.read_bytes())
    rows[0].update(change)
    path = tmp_path / "pins.json"
    path.write_text(json.dumps(rows))
    monkeypatch.setattr(wild, "MANIFEST", path)
    with pytest.raises(ValueError, match="checksum mismatch"):
        wild.manifest()
    monkeypatch.setattr(wild, "MANIFEST_SHA256", sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError):
        wild.manifest()


@pytest.mark.parametrize("day", [-1, 0, 3])
def test_pairs_require_a_later_date_and_keep_extended_prefixes(tmp_path, monkeypatch, day):
    person, lab, field = next(wild._sources())
    lab, raw_lab = _prefix(lab, 0)
    field, raw_field = _prefix(field, day)
    monkeypatch.setattr(wild, "_sources", lambda: [(person, lab, field)])
    monkeypatch.setattr(universe, "CACHE", tmp_path / "lab")
    monkeypatch.setattr(wild, "CACHE", tmp_path / "wild")
    monkeypatch.setattr(wild, "urlopen", Mock(side_effect=AssertionError))
    for pin, raw in ((lab, raw_lab), (field, raw_field)):
        path = wild._path(pin)
        path.parent.mkdir()
        path.write_bytes(raw)
    if day <= 0:
        with pytest.raises(ValueError, match="later calendar date"):
            list(wild.pairs())
    else:
        [(i, gap, first, second)] = list(wild.pairs())
        assert (i, gap) == (person, day)
        assert first.volts.shape == second.volts.shape == (4, 2)


def test_corrupt_missing_symlinked_or_wrong_sensor_member_fails_closed(tmp_path, monkeypatch):
    pin, raw = _prefix(wild.manifest()[0], 2)
    monkeypatch.setattr(wild, "CACHE", tmp_path)
    monkeypatch.setattr(wild, "urlopen", Mock(side_effect=AssertionError))
    path = tmp_path / pin.file
    with pytest.raises(ValueError, match="Missing"):
        wild._local(pin)
    path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    with pytest.raises(ValueError, match="checksum"):
        wild._local(pin)
    other = raw.replace(b"/Raw/1/", b"/Raw/2/")
    path.write_bytes(other)
    with pytest.raises(ValueError, match="member name"):
        wild._local(replace(pin, sha256=sha256(other).hexdigest()))
    path.unlink()
    path.symlink_to(tmp_path / "missing.bin")
    with pytest.raises(ValueError, match="Unsafe"):
        wild._fetch(pin)


@pytest.mark.parametrize(
    "status, delta, extra", [(200, 0, b""), (206, 1, b""), (206, 0, b"x"), (206, 0, b"")]
)
def test_only_an_exact_authenticated_http_range_is_cached(
    tmp_path, monkeypatch, status, delta, extra
):
    pin, raw = _prefix(wild.manifest()[0], 2)
    span = f"{pin.start}-{pin.start + pin.size - 1}"
    monkeypatch.setattr(wild, "CACHE", tmp_path)

    def fake(request, timeout):
        assert timeout > 0
        assert request.full_url == universe.URL.format(archive=pin.archive)
        assert request.get_header("Range") == f"bytes={span}"
        response = BytesIO(raw + extra)
        response.status = status
        response.geturl = lambda: request.full_url
        total = universe.ARCHIVES[pin.archive] + delta
        response.headers = {"Content-Range": f"bytes {span}/{total}"}
        return response

    monkeypatch.setattr(wild, "urlopen", fake)
    dest = tmp_path / pin.file
    if status != 206 or delta or extra:
        with pytest.raises(ValueError):
            wild._fetch(pin)
        assert not dest.exists()
    else:
        wild._fetch(pin)
        assert dest.read_bytes() == raw
        monkeypatch.setattr(wild, "urlopen", Mock(side_effect=AssertionError))
        wild._fetch(pin)
