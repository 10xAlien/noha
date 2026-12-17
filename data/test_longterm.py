"""Offline ds007176 checks using a synthetic BrainVision source."""

from hashlib import sha256
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from data import longterm as data


def _header() -> bytes:
    labels = ["FCZ", "TP8", "TP7", "AF4", "AF3", *(f"x{i}" for i in range(55))]
    lines = [
        "DataFormat=BINARY",
        "DataOrientation=MULTIPLEXED",
        "NumberOfChannels=60",
        "SamplingInterval=1000.0",
        "BinaryFormat=IEEE_FLOAT_32",
        *(f"Ch{i}={name},,0.1,µV" for i, name in enumerate(labels, 1)),
    ]
    return "\r\n".join(lines).encode()


def test_headers_allow_reordered_channels_but_reject_bad_units_or_rate():
    header = _header()
    assert data._indices(header) == [4, 3, 2, 1, 0]
    for bad in (
        header.replace(b"0.1,", b"1,"),
        header.replace(b"TP8", b"TP7"),
        header.replace(b"1000.0", b"2000.0"),
        header.replace(b"MULTIPLEXED", b"VECTORIZED"),
    ):
        with pytest.raises(ValueError):
            data._indices(bad)


def test_source_cache_reference_and_volts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    person = data.PEOPLE[0]
    raw = np.zeros((60000, 60), dtype="<f4")
    raw[:, :5] = [10, 20, 30, 40, 50]
    header, stream = _header(), raw.tobytes()
    compact = np.tile(np.array([40, 30, 20, 10], dtype="<f4"), (60000, 1)).tobytes()
    pins = data.Checksums(*(sha256(value).hexdigest() for value in (header, stream, compact)))
    names = {data.path_for(person, 1, condition): pins for condition in data.CONDITIONS}
    fetch = MagicMock(side_effect=[header, stream, header, stream])
    monkeypatch.setattr(data, "CACHE", tmp_path)
    monkeypatch.setattr(data, "manifest", lambda: names)
    monkeypatch.setattr(data, "fetch", fetch)
    paired = data.load(person, 1)
    assert paired.shape == (2, 4, 9600)
    np.testing.assert_allclose(paired[0, :, 500] * 1e6, [4, 3, 2, 1], atol=0.01)
    np.testing.assert_array_equal(data.load(person, 1), paired)
    assert fetch.call_count == 4
    paths = list(tmp_path.iterdir())
    assert len(paths) == 2
    assert all(p.read_bytes() == compact for p in paths)
    paths[0].write_bytes(b"changed")
    fetch.side_effect = [header, b"wrong source"]
    with pytest.raises(ValueError, match="Source checksum"):
        data.load(person, 1)


def test_range_required(monkeypatch: pytest.MonkeyPatch):
    opener = MagicMock()
    response = opener.return_value.__enter__.return_value
    response.status = 206
    response.headers = {"Content-Range": "bytes 1-3/8"}
    response.read.return_value = b"abc"
    monkeypatch.setattr(data, "urlopen", opener)
    with pytest.raises(ValueError, match="byte range"):
        data.fetch("example", 3)
    assert opener.call_args.args[0].get_header("Range") == "bytes=0-2"
    response.headers = {"Content-Range": "bytes 0-2/8"}
    assert data.fetch("example", 3) == b"abc"
    response.read.return_value = b"ab"
    with pytest.raises(ValueError, match="length"):
        data.fetch("example", 3)


def test_complete_paired_roster():
    assert len(data.manifest()) == 128
    assert len(data.PEOPLE) == len(set(data.PEOPLE)) == 16
    labels = [data.path_for(s, 4, "OE").split("/")[1] for s in data.PEOPLE]
    assert labels.count("ses-V4") == 5
    assert labels.count("ses-V3") == 11
    with pytest.raises(ValueError, match="Unsupported"):
        data.path_for(data.PEOPLE[0], 5, "EO")


@pytest.mark.slow
def test_all_cached_excerpts_are_distinct(monkeypatch: pytest.MonkeyPatch):
    pins = data.manifest()
    if any(not (data.CACHE / (Path(k).stem + ".f32")).exists() for k in pins):
        pytest.skip("Missing optional ds007176 cache")
    monkeypatch.setattr(data, "fetch", lambda *_: pytest.fail("Damaged cache"))
    for person in data.PEOPLE:
        for visit in (1, 2, 3, 4):
            pair = data.load(person, visit)
            assert pair.shape == (2, 4, 9600)
            assert np.isfinite(pair).all()
            assert not np.array_equal(*pair)
