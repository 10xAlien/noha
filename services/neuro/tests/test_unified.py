"""Paired replay, receipts and live requests share the local launcher boundary."""

import pytest
from fastapi.testclient import TestClient
from noha import replay
from noha.loopback import API, ORIGIN
from starlette.websockets import WebSocketDisconnect


def test_local_pairing_required_for_wallet_stream_receipts_and_headset(monkeypatch, tmp_path):
    monkeypatch.setenv("NOHA_RECORDINGS", str(tmp_path))
    for k in ("NOHA_TRIAL", "NOHA_OFFLINE", "NOHA_UNIFIED", "NOHA_GUARDED_LOCAL"):
        monkeypatch.setenv(k, "1")
    monkeypatch.setenv("NOHA_TESTNET", "1")
    with pytest.raises(ValueError, match="offline"):
        replay.create_app()
    monkeypatch.setenv("NOHA_TESTNET", "0")
    monkeypatch.delenv("NOHA_PAIRING", raising=False)
    with pytest.raises(ValueError, match="paired"):
        replay.create_app()
    token = "ba" * 32
    monkeypatch.setenv("NOHA_PAIRING", token)
    headers = {"Origin": ORIGIN, "X-Noha-Vault": "1"}
    with TestClient(replay.create_app(), base_url=API, headers=headers) as client:
        for path in ["/vault", "/vault/receipts/missing", "/headset/health"]:
            assert client.get(path).status_code == 403
            assert client.get(path, headers={"X-Noha-Pairing": "c" * 64}).status_code == 403
        with client.websocket_connect("ws://localhost/ws", headers=headers) as ws:
            ws.receive_json()
            ws.send_text("bad")
            with pytest.raises(WebSocketDisconnect):
                ws.receive_json()
        client.headers["X-Noha-Pairing"] = token
        state = client.get("/vault").json()
        assert state["guarded"] and state["headset"] and not state["testnet"]
        assert client.get("/vault/receipts/missing").status_code == 404
        assert client.get("/headset/health").json()["mode"] == "live"
        assert client.post("/headset/live", json={"action": "status"}).status_code == 403
        assert (
            client.post(
                "/headset/live", json={"action": "status"}, headers={"X-Noha-Session": "a" * 32}
            ).status_code
            == 409
        )
