"""The replay API exposes aggregate public measurements and no sample frames."""

import asyncio
import json
import sys
from pathlib import Path
from subprocess import DEVNULL
from threading import Event
from typing import Any
from unittest.mock import AsyncMock

import numpy as np
import pytest
from fastapi.testclient import TestClient
from noha import protocol as p
from noha import replay
from numpy.typing import NDArray
from pydantic import ValidationError
from starlette.websockets import WebSocketDisconnect

from data.eegmmidb import CACHE


@pytest.fixture(autouse=True)
def signal_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NOHA_TRIAL", raising=False)
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.delenv("NOHA_VAULT_DIR", raising=False)


@pytest.fixture
def signals() -> NDArray[np.float64]:
    t = np.arange(replay.WINDOW) / replay.SAMPLE_RATE
    return np.array([1e-6 * np.sin(2 * np.pi * freq * t) for freq in [10, 6, 18, 0]])


def test_power_and_flat_channel(signals: NDArray[np.float64]) -> None:
    quality, bands = replay.summarize(signals)
    assert quality.perChannel.TP10 == 0
    assert quality.overall == pytest.approx(0.75, abs=0.02)
    assert bands.AF7.alpha == pytest.approx(0.5, abs=0.001)
    assert bands.AF8.theta == pytest.approx(0.5, abs=0.001)
    assert bands.TP9.beta == pytest.approx(0.5, abs=0.001)
    assert bands.TP10.gamma == 0
    with pytest.raises(ValueError, match="finite"):
        replay.summarize(signals[:, :-1])
    signals[0, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        replay.summarize(signals)


def test_replay_api(signals: NDArray[np.float64], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
    monkeypatch.setattr(replay, "HOP", 1)
    start = AsyncMock()
    monkeypatch.setattr(asyncio, "create_subprocess_exec", start)
    with TestClient(replay.create_app(), base_url="http://localhost") as client:
        assert client.get("/health").json() == {
            "mode": "replay",
            "engine": True,
            "chain": False,
            "data": True,
        }
        assert client.post("/intents").status_code == 404
        denied = {"origin": "https://example.org"}
        assert client.get("/health", headers=denied).status_code == 403
        with (
            pytest.raises(WebSocketDisconnect) as exc,
            client.websocket_connect("ws://localhost/ws", headers=denied),
        ):
            pytest.fail("Remote origin admitted")
        assert exc.value.code == 1008
        with client.websocket_connect(
            "ws://localhost/ws", headers={"origin": "http://localhost:3000"}
        ) as ws:
            first, second, third = (p.events.validate_json(ws.receive_text()) for _ in range(3))
            assert first.mode == second.mode == third.mode == "replay"
            assert first.type == "system.mode"
            assert "REPLAYED" in first.data.labels[0]
            assert second.type == "eeg.quality"
            assert third.type == "eeg.bands"
            assert third.data.AF7.alpha == pytest.approx(0.5, abs=0.001)
            assert ws.receive_json()["type"] == "eeg.quality"
    start.assert_not_called()


def test_trial_event_requires_replay_labels() -> None:
    data = {
        "status": "verified",
        "localOnly": True,
        "simulatedResponse": True,
        "finishedAt": 123,
    }
    event = {"type": "auth.trial", "mode": "replay", "ts": 456, "data": data}
    assert isinstance(p.events.validate_python(event), p.AuthTrialEvent)
    for mode in ("mock", "live"):
        with pytest.raises(ValidationError):
            p.events.validate_python({**event, "mode": mode})
    for invalid in (
        {"localOnly": False},
        {"simulatedResponse": False},
        {"simulatedResponse": 1},
        {"finishedAt": None},
        {"status": "running"},
        {"status": "submitted"},
        {"stdout": "diagnostic"},
    ):
        with pytest.raises(ValidationError):
            p.events.validate_python({**event, "data": {**data, **invalid}})


class _Process:
    """Keep the fake child pending until the test releases it or the server stops."""

    def __init__(self) -> None:
        self.started = Event()
        self.finished = Event()
        self.returncode: int | None = None
        self.reaped = False

    async def wait(self) -> int:
        self.started.set()
        while not self.finished.is_set():
            await asyncio.sleep(0.001)
        if self.returncode is None:
            self.returncode = 0
        self.reaped = True
        return self.returncode

    def kill(self) -> None:
        self.returncode = -9
        self.finished.set()


@pytest.mark.parametrize("exit_code, status", [(0, "verified"), (1, "failed")])
def test_one_trial_for_all_connections(
    signals: NDArray[np.float64], monkeypatch: pytest.MonkeyPatch, exit_code: int, status: str
) -> None:
    child = _Process()
    start = AsyncMock(return_value=child)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", start)
    monkeypatch.setenv("NOHA_TRIAL", "1")
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
    monkeypatch.setattr(replay, "HOP", 1)
    with TestClient(replay.create_app(), base_url="http://localhost") as client:
        assert child.started.wait(timeout=2)  # It starts before any browser connects.
        assert client.post("/trial").status_code == 404
        with client.websocket_connect("ws://localhost/ws") as ws:
            assert "simulated blink" in ws.receive_json()["data"]["labels"][-1]
            assert ws.receive_json()["type"] == "eeg.quality"
            assert ws.receive_json()["type"] == "eeg.bands"
            first = p.events.validate_json(ws.receive_text())
            assert isinstance(first, p.AuthTrialEvent)
            assert first.data.status == "running" and first.data.finishedAt is None
            ws.send_json({"command": "start", "args": ["--live"]})
            child.returncode = exit_code
            child.finished.set()
            for _ in range(20):
                for _ in range(3):
                    assert ws.receive_json()["type"] == "eeg.quality"
                    assert ws.receive_json()["type"] == "eeg.bands"
                completed = p.events.validate_json(ws.receive_text())
                assert isinstance(completed, p.AuthTrialEvent)
                if completed.data.status != "running":
                    break
            else:
                pytest.fail("Missing completion event")
            assert completed.data.status == status
            assert completed.data.finishedAt and completed.data.finishedAt <= completed.ts
        with client.websocket_connect("ws://localhost/ws") as ws:
            for _ in range(3):
                ws.receive_json()
            cached = p.events.validate_json(ws.receive_text())
            assert isinstance(cached, p.AuthTrialEvent)
            assert cached.data == completed.data
    start.assert_awaited_once()
    assert start.call_args.args == (sys.executable, "-m", "noha.trial")
    assert all(start.call_args.kwargs[io] == DEVNULL for io in ("stdin", "stdout", "stderr"))
    assert child.reaped


@pytest.mark.parametrize("timeout", [False, True])
def test_trial_start_failure_and_timeout(
    signals: NDArray[np.float64], monkeypatch: pytest.MonkeyPatch, timeout: bool
) -> None:
    child = _Process()
    start = AsyncMock(return_value=child)
    if not timeout:
        start.side_effect = OSError("private diagnostic")
    monkeypatch.setattr(asyncio, "create_subprocess_exec", start)
    monkeypatch.setenv("NOHA_TRIAL", "1")
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
    monkeypatch.setattr(replay, "HOP", 1)
    monkeypatch.setattr(replay, "TRIAL_TIMEOUT", 0.01)
    with (
        TestClient(replay.create_app(), base_url="http://localhost") as client,
        client.websocket_connect("ws://localhost/ws") as ws,
    ):
        for _ in range(100):
            message = p.events.validate_json(ws.receive_text())
            if isinstance(message, p.AuthTrialEvent) and message.data.status != "running":
                assert message.data.status == "failed"
                assert "diagnostic" not in message.model_dump_json()
                break
        else:
            pytest.fail("Expected a failure event")
    start.assert_awaited_once()
    if timeout:
        assert child.returncode == -9 and child.reaped


def test_shutdown_reaps_pending_trial(
    signals: NDArray[np.float64], monkeypatch: pytest.MonkeyPatch
) -> None:
    child = _Process()
    monkeypatch.setattr(asyncio, "create_subprocess_exec", AsyncMock(return_value=child))
    monkeypatch.setenv("NOHA_TRIAL", "1")
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
    with TestClient(replay.create_app()):
        assert child.started.wait(timeout=2)
    assert child.returncode == -9 and child.reaped


@pytest.mark.slow
def test_public_replay() -> None:
    if not (CACHE / "S001R01_raw.fif").is_file():
        pytest.skip("Prepare the public baseline with make data")
    with (
        TestClient(replay.create_app(), base_url="http://localhost") as client,
        client.websocket_connect("ws://localhost/ws") as ws,
    ):
        for expected in ("system.mode", "eeg.quality", "eeg.bands"):
            message = p.events.validate_json(ws.receive_text())
            assert message.type == expected
            assert message.mode == "replay"


def test_optional_aggregate_metrics(
    signals: NDArray[np.float64], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(replay, "CROSSDAY", tmp_path / "crossday.json")
    monkeypatch.setattr(replay, "SEALED", tmp_path / "sealed.json")
    monkeypatch.setattr(replay, "LONGTERM", tmp_path / "longterm.json")
    monkeypatch.setattr(replay, "HOLDOUT", tmp_path / "holdout.json")
    report = tmp_path / "pilot.json"
    paired = tmp_path / "paired.json"
    monkeypatch.setattr(replay, "PILOT", report)
    monkeypatch.setattr(replay, "PAIRED", paired)
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
    with TestClient(replay.create_app(), base_url="http://localhost") as client:
        assert client.get("/metrics").json() == {"mode": "replay", "measurements": {}}
        measured = {"baseline_4s_eer": 0.4, "baseline_12s_genuine_trials": 10}
        payload = {
            "mode": "replay",
            "measurements": {**measured, "private_score": 0.9, "metric_20s_eer": 0.75},
        }
        report.write_text(json.dumps(payload))
        assert client.get("/metrics").json() == {"mode": "replay", "measurements": measured}
        held_out = {"metric_20s_eer": 0.1, "metric_60s_far_low": 0.03, "reference_4s_frr": 0.9}
        paired.write_text(
            json.dumps(
                {
                    "mode": "replay",
                    "measurements": {
                        **held_out,
                        "private_score": 0.3,
                        "baseline_4s_eer": 0.5,
                        "metric_2s_eer": 0.7,
                    },
                    "historical_pilot": {"metric_20s_eer": 0.8},
                }
            )
        )
        assert client.get("/metrics").json()["measurements"] == measured | held_out
        report.unlink()
        assert client.get("/metrics").json()["measurements"] == held_out
        for path in (report, paired):
            for invalid in (
                "broken",
                '{"mode":"live"}',
                '{"mode":"replay","measurements":null}',
            ):
                path.write_text(invalid)
                response = client.get("/metrics")
                assert response.status_code == 503
                assert response.json()["mode"] == "replay"
            path.unlink()


@pytest.fixture
def historical(
    signals: NDArray[np.float64], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> TestClient:
    for name in ("PILOT", "PAIRED", "CROSSDAY", "SEALED", "LONGTERM", "HOLDOUT"):
        original: Path = getattr(replay, name)
        monkeypatch.setattr(replay, name, tmp_path / original.name)
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
    return TestClient(replay.create_app(), base_url="http://localhost")


def _reference(path: Path) -> dict[str, Any]:
    return json.loads((replay.ROOT / "ml" / "metrics" / path.name).read_text())


def test_crossday_metrics_expose_only_historical_counts(historical: TestClient) -> None:
    for path in (replay.CROSSDAY, replay.SEALED):
        path.with_suffix(".local.json").write_text("must never be parsed")
    assert historical.get("/metrics").json()["measurements"] == {}

    memory = _reference(replay.CROSSDAY)
    memory["four_positions"]["runs"][0]["private_score"] = 0.98
    memory["individual"] = {"crossday_injected": 42}
    replay.CROSSDAY.write_text(json.dumps(memory))
    common = {"participants": 16, "runs": 3, "enrolled": 15}
    expected: dict[str, int] = {}
    for name, same, other, repeat in (("four", 31, 0, 8), ("cap61", 33, 1, 9)):
        fields = common | {
            "readings": 3,
            "same_attempts": 45,
            "same_verified": same,
            "other_attempts": 675,
            "other_verified": other,
            "owners_all": repeat,
            "owners_at_least_two": 11,
        }
        expected.update({f"crossday_memory_{name}_paired_{k}": v for k, v in fields.items()})
    assert historical.get("/metrics").json() == {"mode": "replay", "measurements": expected}

    sealed = _reference(replay.SEALED)
    sealed["joint"]["runs"][1]["by_minute"]["3"]["private"] = "sensitive"
    sealed["measurements"] = {"crossday_sealed_four_joint_owners_all": 42}
    replay.SEALED.write_text(json.dumps(sealed))
    common |= {
        "readings": 5,
        "same_attempts": 75,
        "same_unusable": 1,
        "other_unusable": 14,
        "other_attempts": 1125,
        "final_same_attempts": 30,
        "final_other_attempts": 450,
        "final_other_verified": 0,
    }
    joint = common | {
        "same_verified_min": 49,
        "same_verified_max": 52,
        "other_verified_min": 1,
        "other_verified_max": 3,
        "owners_all_min": 6,
        "owners_all_max": 7,
        "owners_both_final": 10,
        "final_same_verified_min": 20,
        "final_same_verified_max": 21,
    }
    paired = common | {
        "same_verified_min": 46,
        "same_verified_max": 47,
        "other_verified": 0,
        "owners_all_min": 4,
        "owners_all_max": 5,
        "owners_both_final_min": 5,
        "owners_both_final_max": 6,
        "final_same_verified": 16,
    }
    additional = {f"crossday_sealed_four_joint_{k}": v for k, v in joint.items()}
    additional.update({f"crossday_sealed_four_paired_{k}": v for k, v in paired.items()})
    assert historical.get("/metrics").json()["measurements"] == expected | additional
    replay.CROSSDAY.unlink()
    assert historical.get("/metrics").json()["measurements"] == additional


def test_crossday_metrics_reject_malformed_reports(historical: TestClient) -> None:
    def reject(path: Path, source: str) -> None:
        path.write_text(source)
        response = historical.get("/metrics")
        assert response.status_code == 503
        assert response.json() == {
            "mode": "replay",
            "detail": "Invalid historical aggregate metrics.",
        }
        path.unlink()

    for path, profile in ((replay.CROSSDAY, "four_positions"), (replay.SEALED, "paired")):
        reject(path, "private diagnostic")
        report = _reference(path)
        for field, value in (
            ("mode", "live"),
            ("conditions", ["closed", "open"]),
            ("evaluation_subjects", 80),
            (profile, {"runs": report[profile]["runs"][:1]}),
        ):
            reject(path, json.dumps({**report, field: value}))
        local = path.with_suffix(".local.json")
        local.write_text(json.dumps(report))
        path.symlink_to(local)
        assert historical.get("/metrics").status_code == 503
        path.unlink()

    for invalid in (-1, 31.0, "31", 46, True, None, float("nan")):
        report = _reference(replay.CROSSDAY)
        report["four_positions"]["runs"][0]["genuine"]["verified"] = invalid
        reject(replay.CROSSDAY, json.dumps(report))
    report = _reference(replay.CROSSDAY)
    report["lab_cap_61"]["runs"][2]["owners_by_verified_count_0_to_3"] = [15, 0, 0, 0]
    reject(replay.CROSSDAY, json.dumps(report))

    for field, value in (("genuine_attempts", 1), ("different_verified", 226)):
        report = _reference(replay.SEALED)
        report["joint"]["runs"][2]["by_minute"]["4"][field] = value
        reject(replay.SEALED, json.dumps(report))
    report = _reference(replay.SEALED)
    report["paired"]["runs"][1]["verified_both_final_readings"] = 15
    reject(replay.SEALED, json.dumps(report))
    report = _reference(replay.SEALED)
    del report["joint"]["runs"][0]["by_minute"]["1"]
    reject(replay.SEALED, json.dumps(report))


def test_optional_controls_are_archived_and_read_only(historical: TestClient) -> None:
    with historical.websocket_connect("ws://localhost/ws?evidence=1") as ws:
        event = p.events.validate_json(ws.receive_text())
        assert event.type == "system.mode"
        assert "Archived controls" in event.data.labels[-1]
        controls = replay.load_controls()
        assert len(controls) == 10
        for expected in controls:
            msg = p.events.validate_json(ws.receive_text())
            assert msg.mode == "replay" and msg.type == "attack.step"
            assert msg.data == expected
        assert ws.receive_json()["type"] == "eeg.quality"
        assert ws.receive_json()["type"] == "eeg.bands"
    assert historical.post("/attacks/impostor/run").status_code == 404


def test_missing_controls_are_labeled(
    historical: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(replay, "load_controls", lambda: ())
    with historical.websocket_connect("ws://localhost/ws?evidence=1") as ws:
        assert "unavailable" in ws.receive_json()["data"]["labels"][-1]
        assert ws.receive_json()["type"] == "eeg.quality"


def test_invalid_controls_do_not_publish(
    historical: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def invalid():
        raise ValueError("do not relay")

    monkeypatch.setattr(replay, "load_controls", invalid)
    with historical.websocket_connect("ws://localhost/ws?evidence=1") as ws:
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
        assert exc.value.code == 1011
        assert "do not relay" not in exc.value.reason
    with historical.websocket_connect("ws://localhost/ws") as ws:
        assert ws.receive_json()["type"] == "system.mode"
        assert ws.receive_json()["type"] == "eeg.quality"


def test_external_studies_are_separate(historical: TestClient) -> None:
    for path in (replay.LONGTERM, replay.HOLDOUT):
        path.write_text(json.dumps(_reference(path)))
    result = historical.get("/metrics").json()["measurements"]
    assert result["external_holdout_four_joint_owners_all"] == 6
    assert result["external_holdout_four_joint_other_attempts"] == 312
    assert result["external_longterm_four_joint_other_verified_min"] == 64
    assert result["external_longterm_four_joint_other_verified_max"] == 65
    replay.HOLDOUT.write_text("invalid")
    assert historical.get("/metrics").status_code == 503


def test_new_studies_reject_mismatched_profile_and_duration(historical: TestClient) -> None:
    path = replay.SEALED.with_name("weighted.json")
    report = _reference(path)
    path.write_text(json.dumps(report))
    fields = historical.get("/metrics").json()["measurements"]
    prefix = "crossday_sealed_four_weighted_"
    assert fields[prefix + "same_verified_min"] == 65
    assert fields[prefix + "same_verified_max"] == 67
    assert fields[prefix + "owners_all"] == 10
    assert fields[prefix + "other_verified"] == 0
    assert fields[prefix + "other_unusable"] == 14
    assert all(key.startswith(prefix) and "cutoff" not in key for key in fields)
    for change in (
        {"model": "ExtendedEncoder"},
        {"cutoff": 0.83},
        {"training_subjects": 33},
        {"calibration_subjects": 11},
        {"enrollment_seconds_per_condition_per_session": 60},
    ):
        path.write_text(json.dumps(report | change))
        assert historical.get("/metrics").status_code == 503
