from pathlib import Path
from typing import get_args

import pytest
from fastapi.testclient import TestClient
from noha import protocol as p

from apps.mock.server import create_app
from services.attacks import fixtures as controls


def test_all_controls_run_as_isolated_local_checks() -> None:
    assert set(controls.CHECKS) == set(get_args(p.Scenario))
    with TestClient(create_app(), base_url="http://localhost") as client:
        client.post("/liveness/challenge").raise_for_status()
        before = client.get("/account").json()
        with client.websocket_connect("ws://localhost/ws") as ws:
            keys = [
                client.post(f"/attacks/{scenario}/run").json()["runId"]
                for scenario in controls.CHECKS
            ]
            steps: list[p.Attack] = []
            for _ in range(60):
                message = p.events.validate_json(ws.receive_text())
                assert message.type != "chain.tx"
                if message.type == "presence.state":
                    assert message.data.state == "PRESENT"
                if message.type == "attack.step":
                    steps.append(message.data)
                if len(steps) == 2 * len(keys):
                    break
            assert len(steps) == 2 * len(keys)
            for key, scenario in zip(keys, controls.CHECKS, strict=True):
                start, end = [item for item in steps if item.runId == key]
                assert start.scenario == end.scenario == scenario
                assert (start.status, end.status) == ("running", "blocked")
                assert end.detail == controls.CHECKS[scenario]
                assert start.hash is end.hash is None
        assert client.get("/account").json() == before


def test_missing_or_broken_positive_control_has_no_outcome(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    vector = tmp_path / "public.bin"
    original = controls.PUBLIC_VECTOR.read_bytes()
    monkeypatch.setattr(controls, "PUBLIC_VECTOR", vector)
    assert controls.run("forged_signature", "absent").status == "error"
    vector.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
    assert controls.run("signature_replay", "broken").status == "error"


def test_unexpected_acceptance_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def accept_any_heartbeat(last: int | None, ts: int) -> bool:
        return True

    monkeypatch.setattr(controls, "fresh", accept_any_heartbeat)
    assert controls.run("stale_heartbeat", "run").status == "accepted"
