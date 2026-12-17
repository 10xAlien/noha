"""Offline fixtures for session identity, temporal boundaries, units and cache integrity."""

import io
import json
from hashlib import sha256
from pathlib import Path
from unittest.mock import MagicMock
from zipfile import ZipFile

import numpy as np
import pytest

from data import heroic


def _record(stream: ZipFile, person: str, date: str, session: str, data: bytes):
    tasks = [
        {"name": "eyes_closed_eyes_open", "start": i, "end": i + 4} for i in (0, 6, 12, 18)
    ]
    info = {
        "params": {"timestamp": date, "eeg_device": "Muse 2", "session_uuid": session},
        "EEG_marks": {
            "EEG_markers": [
                {"name": "closed", "mark": 3, "type": "stimulus"},
                {"name": "open", "mark": 4, "type": "stimulus"},
            ]
        },
        "task_log": tasks,
    }
    folder = f"dataset/{person}/remote/{session}/"
    stream.writestr(folder + "session_info.json", json.dumps(info))
    stream.writestr(folder + "EEG.csv", data)


def _csv() -> bytes:
    # Distinct paired blocks; a large intervening value must stay outside both.
    text = io.StringIO("timestamps,TP9,AF7,AF8,TP10,marker\n")
    text.seek(0, 2)
    for i, code in enumerate((3, 4, 3, 4)):
        for j in range(1024):
            offset = i * 10
            cue = code if j in (0, 1023) else 0
            text.write(
                f"{6 * i + j / 256},{offset + 3},{offset + 1},{offset + 2},{offset + 4},{cue}\n"
            )
        text.write(f"{6 * i + 5},990,990,990,990,85\n")
    return text.getvalue().encode()


def _release(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> bytes:
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        _record(z, "a", "20240206-000005", "later", b"second")
        _record(z, "a", "20240203-235955", "earlier", _csv())
        _record(z, "b", "20240204-100000", "shared", b"file one")
        _record(z, "c", "20240204-100000", "shared", b"file two")
        _record(z, "d", "20240204-100000", "other", b"same content")
        _record(z, "e", "20240210-100000", "another", b"same content")
    raw = buf.getvalue()
    monkeypatch.setattr(heroic, "CACHE", tmp_path)
    monkeypatch.setattr(heroic, "SIZE", len(raw))
    monkeypatch.setattr(heroic, "SHA256", sha256(raw).hexdigest())
    return raw


def test_chronology_excludes_shared_sessions_and_csv_duplicates(monkeypatch, tmp_path):
    raw = _release(monkeypatch, tmp_path)
    path = tmp_path / heroic.FILENAME
    path.write_bytes(raw)
    assert heroic.participants() == (1,)
    assert heroic.days(1) == (0, 3)
    with pytest.raises(ValueError, match="Unknown"):
        heroic.days(0)
    with pytest.raises(ValueError, match="Unknown"):
        heroic.load(1, 3)
    with ZipFile(io.BytesIO(), "w") as session:
        _record(session, "a", "20240404-120000", "first", b"x")
        _record(session, "a", "20240404-190000", "second", b"y")
        with pytest.raises(ValueError, match="calendar"):
            heroic._catalog(session)


def test_download_order_units_epoch_boundaries_and_hash_checks(monkeypatch, tmp_path):
    raw = _release(monkeypatch, tmp_path)
    opener = MagicMock(side_effect=[io.BytesIO(raw[:-1]), io.BytesIO(raw)])
    monkeypatch.setattr(heroic, "urlopen", opener)
    path = tmp_path / heroic.FILENAME
    with pytest.raises(ValueError, match="length"):
        heroic.load(1, 1)
    assert not path.exists()
    pair = heroic.load(1, 1)
    assert pair.shape == (2, 4, 1280)
    for n, offset in enumerate((0, 20)):
        sample = pair[..., n * 640 : (n + 1) * 640]
        expected = np.array([[11, 12, 13, 14], [1, 2, 3, 4]]) + offset
        np.testing.assert_allclose(
            sample * 1e6, np.broadcast_to(expected[..., None], sample.shape), atol=0.03
        )
    assert path.read_bytes() == raw
    path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    with pytest.raises(ValueError, match="checksum"):
        heroic.participants()
    assert opener.call_count == 2


def test_uses_only_marked_complete_epochs_and_never_bridges_clock_gaps():
    t = np.arange(3000) / 256
    marks = np.zeros_like(t)
    marks[[3, 2996]] = 4
    assert heroic._intervals(t, marks, 0, 13, 4) == [3, 1027]
    assert heroic._intervals(t, marks, 0, 13, 3) == []
    assert heroic._intervals(t, marks, 1, 13, 4) == []
    assert heroic._intervals(t * 0.8, marks, 0, 13, 4) == []
    t[900:] += 0.5
    assert heroic._intervals(t, marks, 0, 13, 4) == [900, 1924]
    marks[1500] = 3
    with pytest.raises(ValueError, match="Unexpected event"):
        heroic._intervals(t, marks, 0, 13, 4)


@pytest.mark.slow
def test_cached_release_has_four_or_five_distinct_days():
    if not (heroic.CACHE / heroic.FILENAME).is_file():
        pytest.skip("Optional HEROIC archive absent")
    people = heroic.participants()
    assert len(people) == 12
    total = 0
    for person in people:
        days = heroic.days(person)
        assert days == tuple(sorted(set(days)))
        assert days[0] == 0 and 9 <= days[-1] <= 19
        assert len(days) in (4, 5)
        for ordinal in range(1, len(days) + 1):
            pair = heroic.load(person, ordinal)
            assert pair.shape[:2] == (2, 4)
            assert 0 < pair.shape[-1] <= 9600
            assert pair.shape[-1] % 640 == 0
            total += 1
    assert total == 56
