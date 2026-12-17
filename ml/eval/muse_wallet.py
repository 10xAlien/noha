"""Exercise the local wallet API for every available Muse return visit."""

import os
from collections import Counter
from secrets import SystemRandom, token_hex
from unittest.mock import patch

from fastapi.testclient import TestClient
from noha import replay
from noha.loopback import ORIGIN
from noha.receipt import Receipt

from ml.eval.muse import PEOPLE, ROOT

JOURNALS = ROOT / ".cache" / "muse-wallet"


def trial(client: TestClient, person: int) -> list[str]:
    def state():
        response = client.get("/vault")
        response.raise_for_status()
        snapshot = response.json()
        if not snapshot["muse"] or snapshot["testnet"] or snapshot["persistent"]:
            raise RuntimeError("Expected a disposable Muse replay vault")
        return snapshot

    def call(operation: str, **params: object):
        return client.post(
            "/vault/" + operation, json={"revision": state()["revision"], **params}
        )

    def verify(snapshot: dict, slot: int) -> Receipt:
        proof = snapshot["lastProof"]
        response = client.get("/vault/receipts/" + proof["id"])
        response.raise_for_status()
        receipt = Receipt.model_validate(response.json())
        verified = receipt.verify(commitment)
        if verified.id != proof["id"] or receipt.instruction.minute != slot:
            raise RuntimeError("Invalid or unexpected receipt")
        return receipt

    call("preview", person=person).raise_for_status()
    enrolled = call("enroll", person=person)
    enrolled.raise_for_status()
    commitment = enrolled.json()["account"]["credentialId"]
    results = []
    for first in enrolled.json()["minutes"][::2]:
        if first == 3:
            restored = call("restore")
            restored.raise_for_status()
            if restored.json()["account"]["credentialId"] != commitment:
                raise RuntimeError("Restore changed the signing key")
        balance = state()["account"]["balances"]["XLM"]
        unlock = call("unlock", person=person, minute=first)
        if unlock.status_code == 403:
            results.append("unlock refused")
        else:
            unlock.raise_for_status()
            verify(unlock.json(), first)
            payment = call(
                "sign", person=person, minute=first + 1, amount="1.00", recipient="Ada"
            )
            if payment.status_code == 403:
                results.append("signature refused")
            else:
                payment.raise_for_status()
                receipt = verify(payment.json(), first + 1)
                if (
                    receipt.instruction.unlock != unlock.json()["lastProof"]["id"]
                    or receipt.instruction.stroops != 10_000_000
                ):
                    raise RuntimeError("Payment does not match the reviewed unlock or amount")
                results.append("payment verified")
                continue
        if state()["account"]["balances"]["XLM"] != balance:
            raise RuntimeError("Balance changed on refusal")
    return results


def main() -> None:
    if any(key in os.environ for key in ("NOHA_RECORDINGS", "NOHA_VAULT_DIR")):
        raise SystemExit(
            "Run the public replay study in a separate process without a personal vault."
        )
    root = JOURNALS / token_hex(8)
    print(f"Session journals under {root}", flush=True)
    people = list(PEOPLE)
    SystemRandom().shuffle(people)
    counts: Counter[str] = Counter()
    headers = {"Origin": ORIGIN, "X-Noha-Vault": "1"}
    with (
        patch.dict(os.environ, NOHA_MUSE="1", NOHA_TESTNET="0"),
        patch.object(replay, "ROOT", root),
    ):
        for person in people:
            with TestClient(
                replay.create_app(), base_url="http://localhost", headers=headers
            ) as client:
                counts.update(trial(client, person))
    print(dict(counts))


if __name__ == "__main__":
    main()
