"""Offline evidence is all-or-nothing. No live input or testnet access."""

import socket
from pathlib import Path
from typing import Never, get_args

import pytest
from noha import protocol as p

from data.eegmmidb import CACHE
from services.attacks import UNTESTED, load_controls
from services.attacks import __main__ as controls

_ROOT = Path(__file__).resolve().parents[2]
_SAVED = _ROOT / "ml/metrics/attacks.json"


def test_history_wire_format_and_scope() -> None:
    records = load_controls()
    assert len({r.step for r in records}) == len(records) == 10
    assert {r.scenario for r in records} == set(get_args(p.Scenario)) - set(UNTESTED)
    assert {r.step for r in records if r.status == "accepted"} == {
        "positive_local",
        "positive_payment",
        "positive_renewal",
    }
    assert sum(r.status == "blocked" for r in records) == 7
    for record in records:
        assert record.runId == f"controls-v1-{record.scenario}"
        assert record.step.startswith("positive_") == record.detail.startswith(
            "Positive control."
        )
        assert (record.hash is not None) == ("Archived TESTNET" in record.detail)
        p.events.validate_python(
            {"type": "attack.step", "mode": "replay", "ts": 0, "data": record.model_dump()}
        )
    records[0].detail = "changed by caller"
    assert records[0] != load_controls()[0]


def test_optional_and_invalid_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "attacks.json"
    monkeypatch.setattr("services.attacks._REPORT", path)
    assert load_controls() == ()
    original = _SAVED.read_bytes()
    for changed in (
        b"{",
        b"[]",
        original.replace(b'"blocked"', b'"accepted"', 1),
        original.replace(b'"different_participant"', b'"unknown"', 1),
        original.replace(b'"hash": null', b'"score": 0.5, "hash": null', 1),
        original.replace(b'"hash": null', b'"hash": null, "hash": null', 1),
        original.replace(b'"hash": null', b'"hash": "unverified"', 1),
        original.replace(b"Positive control.", b"Unexpected text.", 1),
    ):
        path.write_bytes(changed)
        with pytest.raises(ValueError):
            load_controls()
    path.unlink()
    path.symlink_to(_SAVED)
    with pytest.raises(ValueError):
        load_controls()


@pytest.mark.parametrize("name", ["expiry", "eeg"])
def test_archive_pin(name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("services.attacks._DEPLOYMENTS", tmp_path)
    for archive in ("expiry.json", "eeg.json"):
        (tmp_path / archive).write_bytes((_ROOT / "deployments" / archive).read_bytes())
    assert load_controls()
    path = tmp_path / f"{name}.json"
    path.write_bytes(path.read_bytes().replace(b'"SUCCESS"', b'"FAILED"'))
    with pytest.raises(ValueError, match="archive"):
        load_controls()


def test_simulated_presence() -> None:
    controls.check_presence()


def test_missing_samples_cannot_count_as_denial(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(**_: object) -> Never:
        raise FileNotFoundError

    monkeypatch.setattr(controls, "load_replay", missing)
    with pytest.raises(FileNotFoundError):
        controls.run_controls()


def test_cli_takes_no_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.argv", ["services.attacks", "anything"])
    with pytest.raises(SystemExit, match="no arguments"):
        controls.main()


@pytest.mark.slow
def test_full_offline_run(
    monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    if not all(
        (CACHE / f"{stem}_raw.fif").is_file()
        for stem in ("S001R01", "S001R02", "S001R03", "S002R02")
    ):
        pytest.skip("Optional public EEGMMIDB cache unavailable")

    def forbidden(*_: object, **__: object) -> Never:
        pytest.fail("Offline evidence must not use the network or a live sensor")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr("noha.live.open_stream", forbidden)
    monkeypatch.setattr("sys.argv", ["services.attacks"])
    controls.main()
    assert capsysbinary.readouterr().out == _SAVED.read_bytes()
