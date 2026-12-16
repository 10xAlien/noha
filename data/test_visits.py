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
