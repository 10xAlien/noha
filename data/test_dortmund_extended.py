"""Offline integrity, acquisition order and minute-boundary tests for extended Dortmund."""

import json
from hashlib import sha256
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from data import dortmund as source
from data import dortmund_extended as data
from data.test_dortmund import _header


def test_prespecified_roster_and_schedule(monkeypatch: pytest.MonkeyPatch):
    full = source.PEOPLE + data.PEOPLE
    assert len(set(full)) == len(full) == 64
    assert list(full) == sorted(full, key=lambda label: sha256(label.encode()).digest())
    paths = data._paths()
    assert len(paths) == 192 and sum(paths.values()) == 288
    for ordinal, (visit, timing) in enumerate(source.VISITS, 1):
        for eye in source.CONDITIONS:
            path = data.path_for("sub-467", ordinal, eye)
            assert path == (
                f"sub-467/ses-{visit}/eeg/sub-467_ses-{visit}_task-{eye}_acq-{timing}_eeg.edf"
            )
            assert paths[path] == (2 if visit == 1 else 1)
    for person, ordinal in ((source.PEOPLE[0], 1), ("sub-467", 0), ("sub-467", 5)):
        with pytest.raises(ValueError):
            data.load(person, ordinal)

    rows = ["participant_id\tsession1\tlate_ses1\tsession2\tlate_ses2"]
    for i in range(608):
        rows.append(f"sub-{i:03d}\tyes\t{int(i < 35)}\t{'yes' if i < 208 else 'no'}\t0")
    raw = "\n".join(rows).encode()
    ordered = sorted(
        (f"sub-{i:03d}" for i in range(35, 208)), key=lambda v: sha256(v.encode()).digest()
    )
    with pytest.raises(ValueError, match="roster"):
        data._selection(raw)
    monkeypatch.setattr(source, "PEOPLE", tuple(ordered[:40]))
    assert data._selection(raw) == tuple(ordered[40:64])


def test_audit_requires_both_first_day_minutes(monkeypatch: pytest.MonkeyPatch):
    person = data.PEOPLE[0]
    visit1 = data.path_for(person, 1, "EyesOpen").removesuffix("eeg.edf")
    visit2 = data.path_for(person, 3, "EyesClosed").removesuffix("eeg.edf")
    paths = {visit1 + "eeg.edf": 2, visit2 + "eeg.edf": 1}
    files = {
        "participants.tsv": b"table",
        "participants.json": b"{}",
        "dataset_description.json": b"{}",
        f"{person}/{person}_sessions.tsv": b"session_id\trecording_year\nses-1\t2018\nses-2\t2023\n",
    }
    for stem, seconds in ((visit1, 180), (visit2, 120)):
        files[stem + "events.tsv"] = b"onset\tduration\ttype\n1\tn/a\tboundary\n"
        files[stem + "eeg.json"] = json.dumps(
            {
                "EEGReference": "FCz",
                "SamplingFrequency": 1000,
                "EEGChannelCount": 64,
                "RecordingType": "continuous",
                "RecordingDuration": seconds,
            }
        ).encode()

    def repin() -> None:
        rows = "".join(f"{sha256(files[k]).hexdigest()}  {k}\n" for k in sorted(files))
        monkeypatch.setattr(data, "SIDECARS", sha256(rows.encode()).hexdigest())

    monkeypatch.setattr(data, "PEOPLE", (person,))
    monkeypatch.setattr(data, "_paths", lambda: paths)
    monkeypatch.setattr(data, "_selection", lambda _: (person,))
    monkeypatch.setattr(source, "fetch", files.__getitem__)
    repin()
    assert data.audit() == {5: 1}
    files[visit1 + "eeg.json"] = files[visit2 + "eeg.json"]
    with pytest.raises(ValueError, match="metadata"):
        data.audit()
    repin()
    with pytest.raises(ValueError, match="duration"):
        data.audit()


@pytest.mark.parametrize(("ordinal", "minutes"), [(1, 2), (3, 1)])
def test_minute_order_and_independent_resampling(
    ordinal: int, minutes: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    header = _header()
    person = data.PEOPLE[0]
    pins = {}
    responses = []
    expected = []
    for eye, sign in zip(source.CONDITIONS, (1, -1), strict=True):
        raw, reduced = [], []
        for magnitude in (1, 10)[:minutes]:
            rows = np.zeros((60, 65, 1000), dtype="<i2")
            rows[:, :4] = sign * magnitude * np.array([4, 6, -3, 12])[None, :, None]
            raw.append(rows.tobytes())
            reduced.append(source._compact(header, raw[-1]))
        expected.append(np.hstack([np.frombuffer(b, "<f4").reshape(4, -1) for b in reduced]))
        path = data.path_for(person, ordinal, eye)
        stream = b"".join(raw)
        buffers = header, stream, b"".join(reduced)
        pins[path] = source.Checksums(*(sha256(x).hexdigest() for x in buffers))
        responses.extend([header, stream])
    fetch = MagicMock(side_effect=responses)
    monkeypatch.setattr(data, "CACHE", tmp_path)
    monkeypatch.setattr(data, "manifest", lambda: pins)
    monkeypatch.setattr(source, "fetch", fetch)
    pair = data.load(person, ordinal)
    assert pair.dtype == np.float64 and pair.shape == (2, 4, minutes * 9600)
    np.testing.assert_array_equal(pair, np.stack(expected))
    for i, path in enumerate(pins):
        assert fetch.call_args_list[2 * i].args == (path, 0, 16_896)
        assert fetch.call_args_list[2 * i + 1].args == (
            path,
            7_816_896,
            minutes * 7_800_000,
            23_416_896,
        )
        assert data._dest(path).stat().st_size == minutes * 153_600
    np.testing.assert_array_equal(data.load(person, ordinal), pair)
    assert fetch.call_count == 4
    path = next(iter(pins))
    data._dest(path).write_bytes(bytes(minutes * source.COMPACT))
    fetch.side_effect = [header, b"changed"]
    with pytest.raises(ValueError, match="source checksum"):
        data.load(person, ordinal)


def test_refuses_short_header_before_fetching_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    header = _header().replace(b"180 ", b"179 ")
    fetch = MagicMock(return_value=header)
    monkeypatch.setattr(data, "CACHE", tmp_path)
    monkeypatch.setattr(source, "fetch", fetch)
    pins = source.Checksums(sha256(header).hexdigest(), "a" * 64, "b" * 64)
    with pytest.raises(ValueError, match="short"):
        data._checked("short.edf", 2, pins)
    assert fetch.call_count == 1 and not list(tmp_path.iterdir())


def test_pins_disjoint_from_previous_cohort(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    assert len(data.manifest()) == 192
    rows = data.MANIFEST.read_text().splitlines()
    original = next(iter(source.manifest().values()))
    broken = rows[0].split()
    broken[1] = original.source
    path = tmp_path / "pins"
    path.write_text("\n".join([" ".join(broken), *rows[1:]]))
    monkeypatch.setattr(data, "MANIFEST", path)
    with pytest.raises(ValueError, match="overlapping"):
        data.manifest()


@pytest.mark.slow
def test_pinned_cache_offline(monkeypatch: pytest.MonkeyPatch):
    if any(not data._dest(path).is_file() for path in data._paths()):
        pytest.skip("Optional extended Dortmund cache is incomplete")
    monkeypatch.setattr(source, "fetch", lambda *_: pytest.fail("Damaged cache"))
    data.prepare()
