from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from noha import protocol as p
from pydantic import ValidationError

from apps.mock import server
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
            "/intents",
            json={"kind": "transfer", "params": {"amount": "3.50", "recipient": "Ada"}},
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
        assert phases == ["built", "signed", "submitted", "success"]
        assert seen == set(
            p.Protocol.model_json_schema()["properties"]["event"]["discriminator"]["mapping"]
        ) - {"system.mode", "auth.trial", "vault.state", "eeg.alpha"}


def test_mock_cannot_emit_vault_notices_or_replay_summaries() -> None:
    with pytest.raises(ValidationError):
        event("vault.state", p.VaultNotice(revision="changed"), 1)
    with pytest.raises(ValidationError):
        event("eeg.alpha", p.AlphaHistory(AF7=[0.2], AF8=[0.1], TP9=[0.4], TP10=[0.3]), 1)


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


def build(client: TestClient, amount: str, recipient: str = "Ada") -> str:
    result = client.post(
        "/intents",
        json={
            "kind": "transfer",
            "params": {"recipient": recipient, "amount": amount, "asset": "XLM"},
        },
    )
    result.raise_for_status()
    return f"/intents/{result.json()['intentId']}"


@pytest.mark.parametrize(("state", "presence"), [("drowsy", "DEGRADED"), ("asleep", "LOCKED")])
def test_alertness_guard(client: TestClient, state: str, presence: str) -> None:
    client.post("/liveness/challenge").raise_for_status()
    signed = build(client, "1")
    client.post(signed + "/approve").raise_for_status()
    new = build(client, "2")
    with client.websocket_connect("ws://localhost/ws") as ws:
        client.post("/mock/alertness", json={"state": state}).raise_for_status()
        transitions = [p.events.validate_json(ws.receive_text()) for _ in range(11)]
        assert [e.data.state for e in transitions if e.type == "alertness.state"] == [
            "awake",
            state,
        ]
        assert [e.data.state for e in transitions if e.type == "presence.state"] == [
            "PRESENT",
            presence,
        ]
    for route in [
        "/liveness/challenge",
        "/enroll/start",
        "/credential/reissue",
        "/agent/requests/demo-order/approve",
        signed + "/submit",
        new + "/approve",
    ]:
        assert client.post(route).status_code == 409
    client.post("/mock/alertness", json={"state": "awake"}).raise_for_status()
    assert client.post("/credential/reissue").status_code == 409
    client.post("/liveness/challenge").raise_for_status()
    assert client.post(signed + "/submit").status_code == 409
    assert client.post(new + "/approve").status_code == 409


def test_only_mock_can_emit_alertness(client: TestClient) -> None:
    assert client.post("/mock/alertness", json={"state": "unknown"}).status_code == 422
    for mode in ("live", "replay"):
        with pytest.raises(ValidationError):
            p.events.validate_python(
                {"type": "alertness.state", "mode": mode, "ts": 100, "data": {"state": "awake"}}
            )


def test_presence_expiry(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    start = server.now()
    monkeypatch.setattr(server, "now", lambda: start)
    client.post("/liveness/challenge").raise_for_status()
    transfer = build(client, "12")
    monkeypatch.setattr(server, "now", lambda: start + 90_000)
    client.post(transfer + "/approve").raise_for_status()
    monkeypatch.setattr(server, "now", lambda: start + 90_001)
    assert client.post(transfer + "/submit").status_code == 409
    with client.websocket_connect("ws://localhost/ws") as ws:
        events = [p.events.validate_json(ws.receive_text()) for _ in range(4)]
        assert events[0].type == "system.mode"
        assert events[2].type == "presence.state" and events[2].data.state == "LOCKED"
        assert events[3].type == "chain.heartbeat" and events[3].data.lastAt == start


def test_mock_allowance_and_history(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post("/liveness/challenge").raise_for_status()
    account = p.Account.model_validate(client.get("/account").json())
    one = build(client, "153.9999999", account.contacts[0].address)
    two = build(client, "0.0000001")
    three = build(client, "1")
    for route in [one, two, three]:
        client.post(route + "/approve").raise_for_status()
    for route in [one, two]:
        client.post(route + "/submit").raise_for_status()
    assert client.post(three + "/submit").status_code == 409
    assert client.post("/agent/requests/demo-order/approve").status_code == 409
    after = p.Account.model_validate(client.get("/account").json())
    assert after.spentToday == "200.0000000"
    assert after.balances["XLM"] == "1086.0000000"
    assert [item.kind for item in after.history[:4]] == ["refused", "refused", "sent", "sent"]
    tomorrow = server.now() + 86_400_000
    monkeypatch.setattr(server, "now", lambda: tomorrow)
    assert client.get("/account").json()["spentToday"] == "0.00"


def test_mock_activity_and_reset(client: TestClient) -> None:
    client.post("/liveness/challenge").raise_for_status()
    client.post("/agent/merchants", json={"name": "Book shop"}).raise_for_status()
    assert client.post("/agent/merchants", json={"name": "BOOK SHOP"}).status_code == 409
    client.post("/agent/requests/demo-order/approve").raise_for_status()
    old = build(client, "10.50")
    issued = client.post("/credential/reissue").json()["credentialId"]
    account = p.Account.model_validate(client.get("/account").json())
    assert account.credentialId == issued
    assert "Book shop" in account.allowlist
    assert account.history[0].kind == "agent"
    assert account.spentToday == "132.00"
    client.post("/mock/reset?empty=true").raise_for_status()
    empty = p.Account.model_validate(client.get("/account").json())
    assert not empty.balances and not empty.history and not empty.allowlist
    assert not client.get("/agent/requests").json()["requests"]
    client.post("/mock/reset").raise_for_status()
    client.post("/liveness/challenge").raise_for_status()
    assert client.post(old + "/approve").status_code == 409
    assert client.get("/agent/requests").json()["requests"]


def test_contact_loss_pauses_learning(client: TestClient) -> None:
    client.post("/enroll/start").raise_for_status()
    client.post("/mock/poor-contact").raise_for_status()
    assert client.post("/enroll/finish").status_code == 409
    assert client.get("/enroll/status").json()["progress"] == 0.5
    client.post("/liveness/challenge").raise_for_status()
    client.post("/enroll/finish").raise_for_status()


@pytest.mark.parametrize(
    "overrides",
    [{"amount": value} for value in ["0", "-0.01", "NaN", "1e3", "Infinity", "1.00000001"]]
    + [{"asset": "USDC"}, {"recipient": "unknown"}, {"recipient": "G" + "A" * 55}],
)
def test_invalid_transfer(client: TestClient, overrides: dict[str, str]) -> None:
    client.post("/liveness/challenge").raise_for_status()
    params = {"amount": "1", "recipient": "Ada", "asset": "XLM", **overrides}
    assert (
        client.post("/intents", json={"kind": "transfer", "params": params}).status_code == 422
    )
