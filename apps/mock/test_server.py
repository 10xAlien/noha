from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from noha import protocol as p
from pydantic import ValidationError

from apps.mock.server import create_app, event, signals


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(), base_url="http://localhost") as test:
        yield test


def test_ui_tour(client: TestClient) -> None:
    assert client.get("/health").json() == {
        "mode": "mock",
        "engine": True,
        "chain": False,
        "data": False,
    }
    assert client.get("/metrics").json()["measurements"] == {}
    assert client.post("/enroll/finish").status_code == 409
    source = client.get("/sources").json()["sources"][0]
    assert client.post("/session/source", json=source).status_code == 200
    assert client.post("/enroll/start").json()["state"] == "collecting"
    assert client.get("/enroll/status").json()["progress"] == 0.5
    assert client.post("/enroll/finish").json()["state"] == "enrolled"
    with client.websocket_connect("ws://localhost/ws") as ws:
        assert p.events.validate_json(ws.receive_text()).type == "system.mode"
        client.post("/liveness/challenge").raise_for_status()
        assert client.get("/account").json()["lastHeartbeat"]
        intent = client.post(
            "/intents", json={"kind": "transfer", "params": {"amount": "3.50"}}
        ).json()
        url = "/intents/" + intent["intentId"]
        assert client.post(url + "/submit").status_code == 409
        assert client.post(url + "/approve").json()["signatureRef"].startswith("mock-")
        assert client.post(url + "/submit").json() == {"mode": "mock", "txHash": None}
        assert client.post(url + "/submit").status_code == 409
        client.post("/attacks/forged_signature/run").raise_for_status()
        client.post("/mock/headset-off").raise_for_status()
        seen: set[str] = set()
        phases: list[str] = []
        for _ in range(36):
            msg = p.events.validate_json(ws.receive_text())
            assert msg.mode == "mock"
            seen.add(msg.type)
            if msg.type == "chain.tx":
                assert msg.data.hash is None
                phases.append(msg.data.status)
            if msg.type == "presence.state" and msg.data.reason == "headset_off":
                break
        assert phases == ["built", "signed", "submitted", "success", "failed"]
        assert seen == set(
            p.Protocol.model_json_schema()["properties"]["event"]["discriminator"]["mapping"]
        ) - {"system.mode", "auth.trial"}


def test_mock_cannot_emit_a_replay_trial() -> None:
    result = p.Trial(status="verified", simulatedResponse=True, localOnly=True, finishedAt=1)
    with pytest.raises(ValidationError):
        event("auth.trial", result, 2)


def test_session_reset_and_agent(client: TestClient) -> None:
    req = client.get("/agent/requests").json()["requests"][0]
    path = f"/agent/requests/{req['id']}/"
    assert client.post(path + "approve").status_code == 409
    client.post("/liveness/challenge").raise_for_status()
    assert client.post(path + "approve").status_code == 200
    assert client.post(path + "deny").status_code == 404
    client.post("/credential/reissue").raise_for_status()
    assert client.post("/credential/reissue").status_code == 409
    client.post(
        "/session/source", json={"kind": "replay", "subjectId": "mock-other"}
    ).raise_for_status()
    client.post("/liveness/challenge").raise_for_status()
    assert client.post("/credential/reissue").status_code == 409
    assert client.post("/attacks/unknown/run").status_code == 422
    assert (
        client.post("/mock/headset-off", headers={"origin": "https://example.org"}).status_code
        == 403
    )


def test_wire_privacy_and_bounds() -> None:
    frame = signals(1, 100, p.Presence(state="PRESENT", since=1))[0].model_dump()
    for mode in ("live", "replay"):
        with pytest.raises(ValidationError):
            p.events.validate_python({**frame, "mode": mode})
    for kind, data in [
        ("auth.score", {"confidence": 1.1, "decision": "accept", "windows": 1}),
        ("auth.score", {"confidence": 1, "decision": "accept", "windows": 1, "raw": 0.12}),
        ("system.mode", {"mode": "live", "labels": ["live"]}),
        ("liveness.result", {"id": "a", "passed": True, "simulated": False}),
        (
            "eeg.frame",
            {"fs": 128, "channels": {"AF7": [1], "AF8": [1, 2], "TP9": [1], "TP10": [1]}},
        ),
    ]:
        with pytest.raises(ValidationError):
            p.events.validate_python({"type": kind, "data": data, "ts": 1, "mode": "mock"})
