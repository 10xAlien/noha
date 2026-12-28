"""The comparison, with stand-ins for the recordings and the shipped files. Nothing is downloaded."""

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copy2

import pytest

from data import boas, heroic
from scripts import browser_replay
from scripts import verify_browser_replay as verify

SHIPPED = browser_replay.WEB
ASSET = json.loads((SHIPPED / verify.ASSET).read_text())


@pytest.fixture
def web(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A copy of the shipped files, stand-in recordings, and a generator that agrees with them."""
    folder = tmp_path / "web"
    for name in (verify.ASSET, verify.MANIFEST):
        (folder / name).parent.mkdir(parents=True)
        copy2(SHIPPED / name, folder / name)
    for source, names in ((heroic, [heroic.FILENAME]), (boas, verify.NIGHT)):
        cache = tmp_path / source.__name__
        cache.mkdir()
        for name in names:
            (cache / name).write_bytes(b"stand-in")
        monkeypatch.setattr(source, "CACHE", cache)
    monkeypatch.setattr(browser_replay, "WEB", folder)
    monkeypatch.setattr(browser_replay, "identity", lambda: deepcopy(ASSET["recordings"]))
    monkeypatch.setattr(browser_replay, "wake", lambda: deepcopy(ASSET["wake"]))

    def pinned(*, download: bool) -> None:
        """Stand-ins count as the pinned recordings."""

    monkeypatch.setattr(verify, "check_sources", pinned)
    return folder


def files(folder: Path) -> dict[Path, tuple[bytes, int]]:
    paths = [folder / verify.ASSET, folder / verify.MANIFEST]
    return {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in paths}


def test_the_shipped_replay_is_what_the_guide_describes() -> None:
    raw = (SHIPPED / verify.ASSET).read_bytes()
    assert (
        sha256(raw).hexdigest() == json.loads((SHIPPED / verify.MANIFEST).read_text())["sha256"]
    )
    people = {row["person"] for row in ASSET["recordings"]}
    assert (len(ASSET["recordings"]), len(people)) == (19, 8)
    assert len([row for row in ASSET["recordings"] if row["visit"] > 2]) == 11
    assert (len(ASSET["wake"]["pairs"]), ASSET["wake"]["start"]) == (11, 422)


def test_a_match_passes_and_writes_nothing(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = files(web), files(SHIPPED)
    assert verify.main([]) == verify.SAME
    assert (files(web), files(SHIPPED)) == before
    out = capsys.readouterr().out
    assert "19 of 19 match. 8 people, 11 later visits" in out
    assert "11 of 11 match. Participant 8 from second 422" in out
    assert json.loads((web / verify.MANIFEST).read_text())["sha256"] in out


def test_one_changed_coefficient_fails(
    web: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = deepcopy(ASSET["recordings"])
    rows[1]["vectors"][0][0] += 2
    monkeypatch.setattr(browser_replay, "identity", lambda: rows)
    before = files(web)
    assert verify.main([]) == verify.DIFFERENT
    assert files(web) == before
    out = capsys.readouterr().out
    assert "18 of 19 match" in out
    assert "Participant 5, Visit 4 differs by up to 0.000002" in out
    assert "exactly" not in out


def test_a_missing_or_added_visit_fails(
    web: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = deepcopy(ASSET["recordings"])
    rows[-1]["visit"] = 3
    monkeypatch.setattr(browser_replay, "identity", lambda: rows)
    assert verify.main([]) == verify.DIFFERENT
    out = capsys.readouterr().out
    assert "Participant 12, Visit 5 is only in the shipped copy" in out
    assert "Participant 12, Visit 3 is only in the rebuilt copy" in out


def test_a_changed_wake_pair_fails(
    web: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    wake = deepcopy(ASSET["wake"])
    wake["pairs"][3][1] += 0.25
    monkeypatch.setattr(browser_replay, "wake", lambda: wake)
    assert verify.main([]) == verify.DIFFERENT
    out = capsys.readouterr().out
    assert "10 of 11 match" in out
    assert "The wake pairs differ by up to 0.250000" in out


@pytest.mark.parametrize("name", [verify.ASSET, verify.MANIFEST])
def test_changed_shipped_files_fail(
    web: Path, name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Only the credit line or the pinned digest changes. Every recording still matches.
    path = web / name
    old, new = (
        ("Richard", "Rihcard") if name == verify.ASSET else ('"sha256": "8', '"sha256": "9')
    )
    path.write_text(path.read_text().replace(old, new, 1))
    assert verify.main([]) == verify.DIFFERENT
    out = capsys.readouterr().out
    assert "19 of 19 match" in out
    assert "SHA-256: rebuilt copy" in out


def test_missing_recordings_are_not_a_pass(
    web: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def never(*_: object, **__: object) -> None:
        raise AssertionError("Nothing may be read or downloaded")

    monkeypatch.setattr(verify, "check_sources", never)
    monkeypatch.setattr(browser_replay, "identity", never)
    (boas.CACHE / verify.NIGHT[0]).unlink()
    assert verify.main([]) == verify.UNCHECKED
    out = capsys.readouterr().out
    assert "Not checked" in out
    assert verify.NIGHT[0] in out
    assert heroic.FILENAME not in out
    assert "make fetch-browser-replay" in out


def test_a_changed_recording_is_not_a_pass(
    web: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # The stand-ins are not the pinned files, so the real check refuses them.
    monkeypatch.undo()
    monkeypatch.setattr(heroic, "CACHE", web.parent / "data.heroic")
    monkeypatch.setattr(boas, "CACHE", web.parent / "data.boas")
    assert verify.main([]) == verify.UNCHECKED
    assert "HEROIC archive length mismatch" in capsys.readouterr().out
