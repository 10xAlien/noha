"""The replay API exposes aggregate public measurements and no sample frames."""

import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from noha import protocol as p
from noha import replay
from starlette.websockets import WebSocketDisconnect

from data.eegmmidb import CACHE


@pytest.fixture
def signals():
    t = np.arange(replay.WINDOW) / replay.SAMPLE_RATE
    return np.array([1e-6 * np.sin(2 * np.pi * freq * t) for freq in [10, 6, 18, 0]])


def test_power_and_flat_channel(signals) -> None:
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


def test_replay_api(signals, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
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
    signals, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    report = tmp_path / "pilot.json"
    monkeypatch.setattr(replay, "PILOT", report)
    monkeypatch.setattr(replay, "load_replay", lambda: signals)
    with TestClient(replay.create_app(), base_url="http://localhost") as client:
        assert client.get("/metrics").json() == {"mode": "replay", "measurements": {}}
        measured = {"baseline_4s_eer": 0.4, "baseline_12s_genuine_trials": 10}
        payload = {"mode": "replay", "measurements": {**measured, "private_score": 0.9}}
        report.write_text(json.dumps(payload))
        assert client.get("/metrics").json() == {"mode": "replay", "measurements": measured}
        for invalid in ("broken", '{"mode":"live"}', '{"mode":"replay","measurements":null}'):
            report.write_text(invalid)
            response = client.get("/metrics")
            assert response.status_code == 503
            assert response.json()["mode"] == "replay"
