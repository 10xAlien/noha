"""Exercise the same origin checks, signing domain and lease as the headset UI."""

from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from noha.live import LiveError
from noha.live_api import create_app
from noha.loopback import API, ORIGIN
from noha.vault.signing import sign_digest

HEADERS = {"Origin": ORIGIN, "X-Noha-Session": "a" * 32}
START = {"action": "connect", "name": "test-outlet", "consent": True}


def test_live_health_is_inert_and_requires_an_absolute_directory(monkeypatch, tmp_path):
    monkeypatch.delenv("NOHA_LIVE_VAULT_DIR", raising=False)
    with TestClient(create_app(), base_url=API) as client:
        assert not client.get("/health").json()["persistent"]
    monkeypatch.setenv("NOHA_LIVE_VAULT_DIR", "relative")
    with pytest.raises(LiveError, match="absolute"):
        create_app()
    monkeypatch.setenv("NOHA_LIVE_VAULT_DIR", str(tmp_path))
    with TestClient(create_app(), base_url=API) as client:
        assert client.get("/health").json()["persistent"]
    assert not (tmp_path / "live-v1").exists()


class Double:
    persistent = False

    def __init__(self):
        self.phase = "off"
        self.consumed = []
        self.seed = bytearray(range(32))
        self.key = sign_digest(self.seed.copy(), bytes(32)).commitment.hex()

    def start(self, name, *, consent):
        assert name == START["name"] and consent
        self.phase = "scanning"
        return self.snapshot()

    def enroll(self, *, save=False):
        assert save == self.persistent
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
            "unlocked": enrolled,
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
        assert client.get("/health").json() == {"mode": "live", "persistent": False}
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
        requested = act("approve").json()
        assert requested["pending"]
        assert act("approve").status_code == 409
        digest = monitor.digest
        assert requested["proofId"] == digest.hex()
        assert act("confirm").status_code == 409
        assert not monitor.consumed
        first = {"action": "confirm", "proofId": requested["proofId"]}
        confirmed = client.post("/live", json=first).json()
        assert confirmed["receipt"] == digest.hex() and confirmed["proofId"] is None
        assert client.post("/live", json=first).status_code == 409
        assert act("confirm").status_code == 409
        second = act("approve").json()
        assert second["pending"] and second["proofId"] != requested["proofId"]
        assert monitor.digest != digest
        assert client.post("/live", json=first).status_code == 409
        assert monitor.consumed == [digest]
        monitor.seed[:] = sha256(b"other").digest()
        assert (
            client.post(
                "/live", json={"action": "confirm", "proofId": second["proofId"]}
            ).status_code
            == 409
        )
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


def test_storage_consent_is_explicit_and_bound_to_enroll(tmp_path):
    monitor = Double()
    monitor.persistent = True
    journal = tmp_path / "local.md"
    with TestClient(create_app(monitor, journal), base_url=API, headers=HEADERS) as client:
        assert client.get("/health").json() == {"mode": "live", "persistent": True}
        assert client.post("/live", json={**START, "save": True}).status_code == 409
        client.post("/live", json=START).raise_for_status()
        assert client.post("/live", json={"action": "enroll"}).status_code == 409
        assert monitor.phase == "scanning"
        assert client.post("/live", json={"action": "enroll", "save": 1}).status_code == 422
        client.post("/live", json={"action": "enroll", "save": True}).raise_for_status()
        assert monitor.phase == "enrolled"
    assert not journal.exists()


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


def test_bound_local_payment_receipt_amount_and_destination(tmp_path):
    from noha.live_payment import LiveReceipt

    monitor = Double()
    journal = tmp_path / "chosen.md"
    with TestClient(create_app(monitor, journal), base_url=API, headers=HEADERS) as client:
        client.post("/live", json=START).raise_for_status()
        client.post("/live", json={"action": "enroll"}).raise_for_status()

        def review(name, amount):
            return client.post(
                "/live",
                json={"action": "approve", "payment": {"recipient": name, "amount": amount}},
            )

        for party, amount in [
            ("Unknown", "1.00"),
            ("Ada", "1e2"),
            ("Ada", "0.00"),
            ("Ada", "1.001"),
            ("Ada", "100.01"),
        ]:
            assert review(party, amount).status_code in {409, 422}
        assert not journal.exists()
        draft = review("Orbit Books", "12.75").json()
        assert draft["payment"]["stroops"] == 127_500_000
        confirm = {"action": "confirm", "proofId": draft["proofId"]}
        assert (
            client.post(
                "/live", json={**confirm, "payment": {"recipient": "Ada", "amount": "1.00"}}
            ).status_code
            == 409
        )
        assert not monitor.consumed
        paid = client.post("/live", json=confirm).json()
        assert paid["availableStroops"] == 872_500_000
        receipt = LiveReceipt.model_validate(paid["signedReceipt"])
        receipt.verify(monitor.key)
        assert receipt.digest == paid["receipt"] == draft["proofId"]
        with pytest.raises(ValueError, match="Signer"):
            receipt.verify("a" * 64)
        for field, changed in [
            ("party", "Ada"),
            ("recipient", "G" + "A" * 55),
            ("stroops", 1_000_000),
            ("nonce", "f" * 64),
        ]:
            modified = receipt.model_copy(deep=True)
            setattr(modified.instruction, field, changed)
            with pytest.raises(ValueError):
                modified.verify(monitor.key)
        assert client.post("/live", json=confirm).status_code == 409
        assert review("Ada", "87.26").status_code == 409
        assert review(receipt.instruction.recipient, "87.25").json()["pending"]
    assert "Orbit Books · 12.75 local XLM · verified" in journal.read_text()
    assert "87.25 local XLM · cancelled" in journal.read_text()
