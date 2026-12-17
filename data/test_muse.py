"""Native Muse clock, epoch and signal checks. Only the first three visits are in scope."""

import json
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np
import pytest

from data import heroic, muse


def _fixture(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> np.ndarray:
    times = np.arange(180 * 256) / 256
    marks = np.zeros_like(times)
    names = ["eyes_closed_eyes_open"] * 2 + ["P300 visual color circles", "video"] * 2
    names.append("P300 visual color circles")
    tasks = []
    for i, name in enumerate(names):
        start = 26 * i
        tasks.append({"name": name, "start": start, "end": start + 24})
        if i < 2:
            marks[(start + 1) * 256 : (start + 24) * 256 : 256] = 3 + i
        elif i % 2 == 0:
            marks[(start + 1) * 256 : (start + 24) * 256 : 256] = 1
    info = {
        "params": {"eeg_device": "Muse 2", "timestamp": "20240101-100000", "session_uuid": "a"},
        "EEG_marks": {
            "EEG_markers": [
                {"name": "closed", "type": "stimulus", "mark": 3},
                {"name": "open", "type": "stimulus", "mark": 4},
            ]
        },
        "task_log": tasks,
    }
    # A small ramp identifies the exact source row. The rest of each channel is a sine.
    uv = times[:, None] + 10 * np.sin(2 * np.pi * times[:, None] * np.arange(8, 12))
    uv[2 * 256, 0] = 999.5
    uv[92 * 256, 3] = -995
    csv = BytesIO()
    csv.write(b"timestamps,TP9,AF7,AF8,TP10,marker\n")
    np.savetxt(csv, np.column_stack((times, uv[:, [2, 0, 1, 3]], marks)), delimiter=",")
    directory = "fixture/one/home/session/"
    path = tmp_path / heroic.FILENAME
    with ZipFile(path, "w") as archive:
        archive.writestr(directory + "session_info.json", json.dumps(info))
        archive.writestr(directory + "EEG.csv", csv.getvalue())
    monkeypatch.setattr(heroic, "CACHE", tmp_path)
    monkeypatch.setattr(heroic, "SIZE", path.stat().st_size)
    monkeypatch.setattr(heroic, "SHA256", sha256(path.read_bytes()).hexdigest())
    return uv * 1e-6


def test_even_odd_before_quality_and_discard_unpaired_tail(monkeypatch, tmp_path):
    raw = _fixture(monkeypatch, tmp_path)
    (a, mask), (b, other) = muse.candidates(1, 1)
    # All task transitions and instructions stay in. Of 45 windows, 44 form pairs.
    expected = raw.reshape(45, 1024, 4).transpose(0, 2, 1)[:-1]
    np.testing.assert_array_equal(a, expected[::2])
    np.testing.assert_array_equal(b, expected[1::2])
    assert not np.shares_memory(a, b)
    assert np.argwhere(~mask).tolist() == [[0, 0]]
    assert np.argwhere(~other).tolist() == [[11, 3]]
    first, second = muse.load(1, 1)
    np.testing.assert_array_equal(first, a[1:])
    np.testing.assert_array_equal(second, np.delete(b, 11, axis=0))
    with pytest.raises(ValueError, match="visit"):
        muse.candidates(1, 2)


def test_native_channel_checks_are_independent_and_use_raw_volts():
    time = np.arange(1024) / 256
    source = 20e-6 * np.sin(2 * np.pi * 12 * time)
    x = np.tile(source, (9, 4, 1))
    x[0, 0] += 940e-6
    x[1, 0, 25] = np.nan
    x[2, 0, :26] = 0
    x[3, 0, :25] = 0
    x[4, 0] *= 9
    x[5, 0, 600] = 350e-6
    x[6, 0, -256:] *= 0.005
    x[7, 0] *= 19
    x[8, 0, 10] = 950e-6
    expected = np.ones((9, 4), dtype=bool)
    expected[[0, 1, 2, 5, 6, 7, 8], 0] = False
    np.testing.assert_array_equal(muse.quality(x), expected)
    assert muse.quality(x[:0]).shape == (0, 4)
    with pytest.raises(ValueError, match="native"):
        muse.quality(x[..., :640])


def test_native_clock_jump_and_elapsed_tolerance():
    times = np.arange(12 * 256) / 256
    assert muse._windows(times) == [0, 1024, 2048]
    assert muse._windows(times[:1023]) == []
    for sign in (1, -1):
        jumped = times.copy()
        jumped[900:] += sign * 0.5
        assert muse._windows(jumped) == [900, 1924]
        assert muse._windows(np.linspace(0, (1023 + sign * 16) / 256, 1024)) == []
        assert muse._windows(np.linspace(0, (1023 + sign * 15) / 256, 1024)) == [0]


def test_failed_contacts_never_become_placeholder_channels(monkeypatch):
    x = np.ones((3, 4, 1024)) * 1e-3
    monkeypatch.setattr(muse, "candidates", lambda *_: ((x, muse.quality(x)),) * 2)
    assert all(read.shape == (0, 4, 1024) for read in muse.load(1, 1))


def test_development_opens_one_archive_and_only_visits_two_and_three(monkeypatch):
    opened = []
    requested = []
    archive = object()

    @contextmanager
    def source():
        opened.append(archive)
        yield (
            archive,
            tuple(
                tuple(SimpleNamespace(path=(person, day)) for day in range(1, 6))
                for person in range(1, 13)
            ),
        )

    def split(stream, path):
        assert stream is archive
        requested.append(path)
        person, day = path
        x = np.zeros((2, 4, 1024)) + person * 10 + day
        mask = np.ones((2, 4), dtype=bool)
        mask[0, 0] = False
        return (x, mask), (-x, mask)

    monkeypatch.setattr(muse, "_source", source)
    monkeypatch.setattr(muse, "_split", split)
    result = muse.development()
    assert opened == [archive]
    assert requested == [(i, j) for i in range(1, 13) for j in (2, 3)]
    assert len(result) == 12
    for person, visits in enumerate(result, start=1):
        for ordinal, epochs in enumerate(visits, start=2):
            assert epochs.shape == (2, 4, 1024)
            assert np.all(epochs[0] == person * 10 + ordinal)
            np.testing.assert_array_equal(epochs[0], -epochs[1])


@pytest.mark.slow
def test_cached_development_visits_only():
    if not (heroic.CACHE / heroic.FILENAME).is_file():
        pytest.skip("Optional HEROIC archive absent")
    counts = []
    with heroic._source() as (archive, catalog):
        assert len(catalog) == 12
        for visits in catalog:
            for visit in visits[:3]:
                parts = muse._split(archive, visit.path)
                counts.append([(len(x), valid.all(axis=1).sum()) for x, valid in parts])
    totals = np.array(counts).reshape(12, 3, 2, 2).sum(axis=0)
    np.testing.assert_array_equal(totals[:, :, 0], [[647, 647], [667, 667], [666, 666]])
    np.testing.assert_array_equal(totals[:, :, 1], [[508, 507], [606, 605], [561, 559]])
