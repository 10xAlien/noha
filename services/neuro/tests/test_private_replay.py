"""Offline console integration with two imported synthetic EEG sessions."""

from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from noha import replay
from noha.loopback import WEB
from noha.receipt import Receipt

from data import visits
from scripts.prepare_recordings import prepare


@pytest.mark.parametrize("extended", [False, True], ids=["v1", "v2"])
@pytest.mark.parametrize("separate_later", [False, True], ids=["two-minutes", "two-sessions"])
def test_import_enroll_restore_unlock_sign_and_verify(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, extended: bool, separate_later: bool
) -> None:
    def unexpected(*_: object, **__: object) -> None:
        pytest.fail("Private mode requested a public recording or trial")

    monkeypatch.setattr(visits, "fetch", unexpected)
    monkeypatch.setattr(replay, "_summaries", unexpected)
    monkeypatch.setattr(replay, "_trial", unexpected)
    monkeypatch.setattr(replay, "ROOT", tmp_path)
    monkeypatch.delenv("NOHA_VAULT_DIR", raising=False)
    monkeypatch.setenv("NOHA_TRIAL", "1")
    monkeypatch.setenv("NOHA_TESTNET", "0")
    directory = tmp_path.resolve() / "personal"
    monkeypatch.setenv("NOHA_RECORDINGS", str(directory))

    # Closely related synthetic EEG with a distinct perturbation per minute and visit.
    rng = np.random.default_rng(401)
    base = rng.normal(scale=8, size=(2, 9600, 4))

    def session(label: str, minutes: int) -> list[str]:
        files = []
        for kind, samples in zip(("open", "closed"), base, strict=True):
            path = tmp_path / f"{label}-{kind}.csv"
            data = np.tile(samples, (minutes, 1))
            data += rng.normal(scale=0.01, size=data.shape)
            np.savetxt(path, data, delimiter=",", header="AF7,AF8,TP9,TP10", comments="")
            files.append(str(path))
        return files

    prepare(
        directory,
        ["2026-10-10", *session("first", 2)],
        ["2026-11-12", *session("later", 1 if separate_later else 2)],
        160,
        "uV",
        enroll_second=session("first-post", 2) if extended else None,
        later_second=session("later-post", 1) if separate_later else None,
    )
    headers = {"Origin": WEB, "X-Noha-Vault": "1"}
    with TestClient(
        replay.create_app(), base_url="http://127.0.0.1", headers=headers
    ) as client:

        def change(path: str, **params: object) -> dict:
            revision = client.get("/vault").json()["revision"]
            result = client.post(f"/vault/{path}", json={"revision": revision, **params})
            assert result.status_code == 200, result.text
            assert str(directory) not in result.text and "2026-10-10" not in result.text
            return result.json()

        initial = client.get("/vault").json()
        assert (
            initial["local"] and initial["minutes"] == [4, 5] and initial["defaultPerson"] == 0
        )
        quality = change("preview", person=0)
        assert (
            quality["first"]
            == quality["second"]
            == quality["total"]
            == (30 if extended else 15)
        )
        assert quality["required"] == (20 if extended else 10)
        assert client.get("/vault").json() == initial
        enrolled = change("enroll", person=0)
        preview = client.post(
            "/vault/preview", json={"person": 0, "revision": enrolled["revision"]}
        )
        assert preview.status_code == 409
        assert client.get("/vault").json() == enrolled
        signer = enrolled["account"]["credentialId"]
        restored = change("restore")
        assert restored["account"]["credentialId"] == signer
        assert restored["unlockedUntil"] is None
        unlocked = change("unlock", person=0, minute=4)
        assert unlocked["unlockMinute"] == 4
        payment = {"amount": "7.25", "recipient": "Ada", "person": 0}
        reused = client.post(
            "/vault/sign", json={**payment, "minute": 4, "revision": unlocked["revision"]}
        )
        assert reused.status_code == 409
        paid = change("sign", minute=5, **payment)
        assert paid["account"]["balances"]["XLM"] == "492.75"
        assert len(paid["account"]["history"]) == 1
        ref = paid["lastProof"]["id"]
        receipt = Receipt.model_validate(client.get(f"/vault/receipts/{ref}").json())
        assert receipt.verify(signer).id == ref
        assert receipt.instruction.unlock == unlocked["lastProof"]["id"]
        assert receipt.instruction.stroops == 72_500_000
        assert receipt.instruction.minute == 5
        with client.websocket_connect("ws://127.0.0.1/ws") as ws:
            mode = ws.receive_json()
            assert mode["mode"] == "replay"
            assert "local recordings" in mode["data"]["labels"][0].lower()
            assert ws.receive_json()["type"] == "eeg.quality"
            assert ws.receive_json()["type"] == "eeg.bands"

    (journal,) = (tmp_path / ".cache" / "replay-transactions").glob("*.md")
    activity = journal.read_text()
    assert ref in activity and unlocked["lastProof"]["id"] in activity
    assert "Refused (409)" in activity
    assert "2026-10-10" not in activity and str(directory) not in activity
