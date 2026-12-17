"""First-day signal checks publish only quality counts and leave the vault untouched."""

from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from noha import replay
from noha.crossday import EPOCHS, MIN_CLEAN
from noha.encoder import WINDOW
from noha.matching import usable_channels
from noha.recordings import Recordings

from data import visits


def test_out_of_range_channel_is_excluded_before_computing_variance() -> None:
    samples = np.random.default_rng(71).normal(0, 8e-6, (4, WINDOW))
    samples[1, 0] = np.finfo(np.float64).max
    with np.errstate(over="raise"):
        assert usable_channels(samples).tolist() == [True, False, True, True]


def test_respects_pair_alignment_without_exposing_samples(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pairs = np.random.default_rng(71).normal(0, 8e-6, (2, 2, 4, WINDOW * EPOCHS))
    # Three losses on different sensors each remove a different paired interval.
    pairs[0, 0, 0, :WINDOW] = 0
    pairs[0, 1, 1, WINDOW : 2 * WINDOW] = 0
    pairs[0, 1, 2, 2 * WINDOW : 3 * WINDOW] = 0
    pairs[1, 1, 3, : 6 * WINDOW] = 0

    def first_day(person: int, session: int, minute: int = 1, *, closed: bool):
        assert person == 46 and session in (1, 2) and minute in (1, 2)
        return pairs[session - 1, int(closed)]

    def unexpected(*_: object) -> None:
        pytest.fail("A preview cannot create a credential")

    monkeypatch.setattr(visits, "load", first_day)
    monkeypatch.setattr(visits, "repeat", first_day)
    monkeypatch.setattr(Recordings, "enroll", unexpected)
    monkeypatch.setattr(replay, "_summaries", list)
    monkeypatch.setattr(replay, "ROOT", tmp_path)
    monkeypatch.setenv("NOHA_TRIAL", "1")
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)
    monkeypatch.delenv("NOHA_VAULT_DIR", raising=False)
    headers = {"Origin": "http://localhost:3000", "X-Noha-Vault": "1"}
    # This check needs no lifespan tasks or separate PhysioNet trial.
    client = TestClient(replay.create_app(), base_url="http://127.0.0.1", headers=headers)
    before = client.get("/vault").json()
    body = {"person": 46, "revision": before["revision"]}
    response = client.post("/vault/preview", json=body)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json() == {
        "mode": "replay",
        "perChannel": {"AF7": 28, "AF8": 28, "TP9": 28, "TP10": 18},
        "first": 24,
        "second": 18,
        "required": 2 * MIN_CLEAN,
        "total": 2 * EPOCHS,
    }
    assert client.get("/vault").json() == before
    assert client.post("/vault/preview", json={**body, "person": 0}).status_code == 422
    assert client.post("/vault/preview", json={**body, "revision": "0" * 32}).status_code == 409
    assert client.post("/vault/preview", json={**body, "minute": 5}).status_code == 422
    assert (
        client.post(
            "/vault/preview", json=body, headers={"Origin": "https://example.org"}
        ).status_code
        == 403
    )
    assert client.get("/vault").json() == before
    assert not list((tmp_path / ".cache" / "replay-transactions").glob("*.md"))
