"""Exercise the same origin checks, signing domain and lease as the headset UI."""

from hashlib import sha256

from fastapi.testclient import TestClient
from noha.live_api import create_app
from noha.loopback import API, ORIGIN
from noha.vault.signing import sign_digest

HEADERS = {"Origin": ORIGIN, "X-Noha-Session": "a" * 32}
START = {"action": "connect", "name": "test-outlet", "consent": True}


class Double:
    def __init__(self):
        self.phase = "off"
        self.consumed = []
        self.seed = bytearray(range(32))
        self.key = sign_digest(self.seed.copy(), bytes(32)).commitment.hex()

    def start(self, name, *, consent):
        assert name == START["name"] and consent
        self.phase = "scanning"
        return self.snapshot()

    def enroll(self):
        self.phase = "enrolled"
        return self.snapshot()

    def submit(self, digest):
        self.digest = digest
        self.phase = "verified"
        return self.snapshot()

    def consume(self, digest):
        assert self.digest == digest and self.phase == "verified"
        self.consumed.append(digest)
        self.phase = "enrolled"
        return sign_digest(self.seed.copy(), digest)

    def stop(self):
        self.phase = "off"
        return self.snapshot()

    def snapshot(self):
        enrolled = self.phase in {"verified", "enrolled"}
        return {
            "phase": self.phase,
            "enrolled": enrolled,
            "verified": self.phase == "verified",
            "commitment": self.key if enrolled else None,
        }


def test_consent_origin_lease_and_closed_schema(tmp_path):
    monitor = Double()
    clock = [10]
    with TestClient(
        create_app(monitor, tmp_path / "local.md", lambda: clock[0]), base_url=API
    ) as client:
        for headers in ({}, {**HEADERS, "Origin": "https://example.com"}, {"Origin": ORIGIN}):
            assert client.post("/live", headers=headers, json=START).status_code == 403
        client.headers.update(HEADERS)
        assert client.post("/live", json={**START, "consent": False}).status_code == 409
        refused = client.post("/live", json={**START, "digest": "sensitive"})
        assert refused.status_code == 422 and "sensitive" not in refused.text
        assert monitor.phase == "off"
        assert client.post("/live", json=START).status_code == 200
        assert (
            client.post(
                "/live", json={"action": "stop"}, headers={"X-Noha-Session": "b" * 32}
            ).status_code
            == 409
        )
        assert monitor.phase == "scanning"
        clock[0] += 5
        assert client.post("/live", json={"action": "enroll"}).status_code == 409
        assert monitor.phase == "off"


def test_one_time_confirmation_commitment_and_journal(tmp_path):
    monitor = Double()
    journal = tmp_path / "local.md"
    with TestClient(create_app(monitor, journal), base_url=API, headers=HEADERS) as client:

        def act(action):
            return client.post("/live", json={"action": action})

        assert client.post("/live", json=START).headers["cache-control"] == "no-store"
        assert act("approve").status_code == 409
        assert act("enroll").status_code == 200
        assert act("approve").json()["pending"]
        assert act("approve").status_code == 409
        digest = monitor.digest
        assert act("confirm").json()["receipt"] == digest.hex()
        assert act("confirm").status_code == 409
        assert act("approve").json()["pending"]
        assert monitor.digest != digest
        monitor.seed[:] = sha256(b"other").digest()
        assert act("confirm").status_code == 409
        assert act("approve").json()["pending"]
        cancelled = monitor.digest
        assert act("stop").status_code == 200
        assert act("confirm").status_code == 409
        assert cancelled not in monitor.consumed
    rows = journal.read_text().splitlines()
    assert [r.split(" · ")[3] for r in rows] == [
        "requested",
        "verified",
        "requested",
        "refused",
        "requested",
        "cancelled",
    ]


def test_automatic_denial_and_lease_journal(tmp_path):
    clock = [10]
    monitor = Double()
    journal = tmp_path / "local.md"
    with TestClient(
        create_app(monitor, journal, lambda: clock[0]), base_url=API, headers=HEADERS
    ) as client:

        def act(action):
            return client.post("/live", json={"action": action})

        client.post("/live", json=START).raise_for_status()
        act("enroll").raise_for_status()
        act("approve").raise_for_status()
        monitor.phase = "enrolled"
        assert not act("status").json()["pending"]
        assert act("confirm").status_code == 409
        act("approve").raise_for_status()
        clock[0] += 5
        assert act("confirm").status_code == 409
        assert monitor.phase == "off"
        assert not monitor.consumed
    outcomes = [row.split(" · ")[3] for row in journal.read_text().splitlines()]
    assert outcomes == ["requested", "refused", "requested", "cancelled"]


def test_journal_failure_prevents_confirmation(tmp_path):
    monitor = Double()
    journal = tmp_path / "local.md"
    journal.mkdir()
    with TestClient(create_app(monitor, journal), base_url=API, headers=HEADERS) as client:
        client.post("/live", json=START).raise_for_status()
        client.post("/live", json={"action": "enroll"}).raise_for_status()
        result = client.post("/live", json={"action": "approve"})
        assert result.status_code == 503
        assert monitor.phase == "off"
        assert not hasattr(monitor, "digest")
