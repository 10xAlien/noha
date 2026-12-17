"""Offline checks for the cross-visit corpus."""

from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

from data import visits


def test_manifest():
    listed = [line.split() for line in visits.MANIFEST.read_text().splitlines()]
    expected = {
        visits.stem(s, v) + suffix
        for s in range(1, 61)
        for v in (1, 3)
        for suffix in ("channels.tsv", "eeg.eeg")
    }
    assert sorted(k for _, k in listed) == sorted(expected)
    assert all(len(bytes.fromhex(d)) == 32 for d, _ in listed)
    with pytest.raises(ValueError):
        visits.stem(1, 2)


def test_validate_units_order_and_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    fields = ["name\ttype\tunits\tsampling_frequency"]
    names = [*visits.CHANNELS[::-1], *map(str, range(57))]
    table = "\n".join(fields + [f"{name}\tEEG\tuV\t500" for name in names]).encode()
    assert visits.positions(table) == [3, 2, 1, 0]
    with pytest.raises(ValueError):
        visits.positions(table.replace(b"uV", b"V"))
    raw = np.tile(np.arange(61, dtype="<f4"), (30000, 1)).tobytes()
    sources = {visits.stem(1, 1) + k: v for k, v in (("channels.tsv", table), ("eeg.eeg", raw))}
    manifest = tmp_path / "hashes"
    manifest.write_text("".join(f"{sha256(v).hexdigest()} {k}\n" for k, v in sources.items()))
    monkeypatch.setattr(visits, "CACHE", tmp_path)
    monkeypatch.setattr(visits, "MANIFEST", manifest)
    monkeypatch.setattr(visits, "fetch", lambda remote, size: sources[remote])
    x = visits.load(1, 1)
    assert x.shape == (4, 9600)
    np.testing.assert_allclose(x[:, 100] * 1e6, [3, 2, 1, 0], atol=0.01)
    path = tmp_path / Path(next(iter(sources))).name
    path.write_bytes(b"changed")
    sources[next(iter(sources))] = b"unexpected"
    with pytest.raises(ValueError, match="checksum"):
        visits.load(1, 1)


def test_additional_recordings_are_disjoint():
    closed = {
        visits.stem(s, v, closed=True) + suffix
        for s in range(1, 61)
        for v in (1, 3)
        for suffix in ("channels.tsv", "eeg.eeg")
    }
    repeated = {
        visits._prefix(s, 2, c) + suffix
        for s in range(33, 61)
        for c in (True, False)
        for suffix in ("channels.tsv", "eeg.eeg")
    } | {
        visits.stem(s, 3, closed=c) + f"eeg.eeg.m{minute}"
        for s in range(45, 61)
        for c in (True, False)
        for minute in (2, 3)
    }
    last = {
        visits.stem(s, 3, closed=c) + f"eeg.eeg.m{minute}"
        for s in range(45, 61)
        for c in (True, False)
        for minute in (4, 5)
    }
    pooled = {
        visits.stem(s, 3, closed=c) + "eeg.eeg.m2" for s in range(33, 45) for c in (True, False)
    }
    enrollment = {
        visits._prefix(s, session, closed_flag) + "eeg.eeg.m2"
        for s in range(33, 61)
        for session in (1, 2)
        for closed_flag in (False, True)
    } | {name for name in repeated if name.endswith("channels.tsv")}
    signals = []
    for manifest, names in (
        (visits.MANIFEST, None),
        (visits.CLOSED_MANIFEST, closed),
        (visits.REPEATS, repeated),
        (visits.RETURN, last),
        (visits.POOLED, pooled),
        (visits.ENROLLMENT, enrollment),
    ):
        entries = [line.split() for line in manifest.read_text().splitlines()]
        if names:
            assert sorted(name for _, name in entries) == sorted(names)
        assert all(len(bytes.fromhex(d)) == 32 for d, _ in entries)
        signals.extend(d for d, name in entries if "eeg.eeg" in name)
    assert len(signals) == len(set(signals)) == 560
    assert [visits.CAP_CHANNELS.index(c) for c in visits.CHANNELS] == [2, 34, 21, 52]
    for invalid in ((32, 2, 1), (44, 3, 3), (45, 3, 1), (45, 2, 3), (45, 3, 6)):
        with pytest.raises(ValueError):
            visits.repeat(*invalid)


def test_byte_offset_must_be_honored(monkeypatch):
    from unittest.mock import MagicMock

    opener = MagicMock()
    response = opener.return_value.__enter__.return_value
    response.status = 206
    response.headers = {"Content-Range": "bytes 0-2/9"}
    response.read.return_value = b"xyz"
    monkeypatch.setattr(visits, "urlopen", opener)
    with pytest.raises(ValueError, match="range"):
        visits.fetch("example", 3, start=3)
    assert opener.call_args.args[0].get_header("Range") == "bytes=3-5"
    response.headers = {"Content-Range": "bytes 3-5/9"}
    assert visits.fetch("example", 3, start=3) == b"xyz"
    response.read.return_value = b"xy"
    with pytest.raises(ValueError, match="Incomplete"):
        visits.fetch("example", 3, start=3)


@pytest.mark.slow
def test_full_cap_contains_unchanged_four_positions(monkeypatch):
    prefix = visits.stem(45, 3, closed=True)
    for suffix in ("channels.tsv", "eeg.eeg.m2"):
        if not (visits.CACHE / Path(prefix + suffix).name).is_file():
            pytest.skip("Optional OpenNeuro cache unavailable")
    monkeypatch.setattr(visits, "fetch", lambda *_, **kw: pytest.fail("network requested"))
    x = visits.repeat(45, 3, 2, closed=True, full=True)
    assert x.shape == (61, 9600)
    np.testing.assert_array_equal(x[[2, 34, 21, 52]], visits.repeat(45, 3, 2, closed=True))


def test_paced_prefetch_only_checks_pinned_source_bytes(monkeypatch):
    seen = []

    def checked(prefix, minute, closed, extra):
        seen.append((prefix, minute, closed, extra))
        return b"table", b"no decoding allowed"

    monkeypatch.setattr(visits, "_verified_source", checked)
    visits.prepare_return((1, 2, 3, 4, 5))
    assert len(seen) == 16 * 2 * 5
    assert set(seen) == {
        (visits.stem(person, 3, closed=closed), minute, closed, extra)
        for person in range(45, 61)
        for closed in (True, False)
        for minute, extra in enumerate(
            (None, visits.REPEATS, visits.REPEATS, visits.RETURN, visits.RETURN), start=1
        )
    }
    for bad in [(), (0,), (6,)]:
        with pytest.raises(ValueError):
            visits.prepare_return(bad)
