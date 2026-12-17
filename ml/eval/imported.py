"""Exercise the local CSV importer and wallet API on the reserved Dortmund recordings."""

import os
from collections import Counter
from pathlib import Path
from secrets import SystemRandom, token_hex
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from noha import replay
from noha.loopback import ORIGIN
from noha.receipt import Receipt

from data import dortmund_extended as study
from scripts.prepare_recordings import prepare

JOURNALS = Path(__file__).resolve().parents[2] / ".cache" / "imported-study"


def prepare_session(root: Path, person: str) -> Path:
    """Generate four disjoint public CSV pairs in a temporary private directory."""

    def pair(ordinal: int) -> list[str]:
        eeg = study.load(person, ordinal)
        paths = []
        for i, signal in enumerate(eeg):
            path = root / f"slot-{ordinal}-{i}.csv"
            np.savetxt(path, signal.T, delimiter=",", header="AF7,AF8,TP9,TP10", comments="")
            paths.append(str(path))
        return paths

    output = root / "visits"
    # The published dates give years. Use synthetic dates only to enforce visit order.
    prepare(
        output,
        ["2000-01-01", *pair(1)],
        ["2005-01-01", *pair(3)],
        160,
        "V",
        enroll_second=pair(2),
        later_second=pair(4),
        cap_offsets=True,
    )
    return output


def trial(client: TestClient) -> str:
    def call(operation: str, **params: object):
        response = client.get("/vault")
        response.raise_for_status()
        state = response.json()
        if not state["local"] or state["persistent"] or state["testnet"]:
            raise RuntimeError("Expected an isolated local replay vault")
        return client.post(
            "/vault/" + operation, json={"revision": state["revision"], **params}
        )

    preview = call("preview", person=0)
    preview.raise_for_status()
    if preview.json()["total"] != 30 or preview.json()["required"] != 20:
        raise RuntimeError("Unexpected enrollment protocol")
    enrollment = call("enroll", person=0)
    enrollment.raise_for_status()
    signer = enrollment.json()["account"]["credentialId"]
    restored = call("restore")
    restored.raise_for_status()
    if restored.json()["account"]["credentialId"] != signer:
        raise RuntimeError("Restore changed the signer")
    unlock = call("unlock", person=0, minute=4)
    if unlock.status_code in (403, 422):
        return "unlock refused"
    unlock.raise_for_status()
    paid = call("sign", person=0, minute=5, amount="1.00", recipient="Ada")
    if paid.status_code in (403, 422):
        return "approval refused"
    paid.raise_for_status()
    result = paid.json()
    ref = result["lastProof"]["id"]
    receipt = Receipt.model_validate(client.get(f"/vault/receipts/{ref}").json())
    receipt.verify(signer)
    if (
        receipt.instruction.unlock != unlock.json()["lastProof"]["id"]
        or receipt.instruction.minute != 5
        or receipt.instruction.stroops != 10_000_000
        or result["account"]["balances"]["XLM"] != "499.00"
    ):
        raise RuntimeError("Receipt or balance mismatch")
    return "verified"


def run() -> Path:
    root = JOURNALS / token_hex(12)
    root.mkdir(mode=0o700, parents=True)
    output = root / "journal.md"
    people = list(study.PEOPLE)
    SystemRandom().shuffle(people)
    totals: Counter[str] = Counter()
    headers = {"Origin": ORIGIN, "X-Noha-Vault": "1"}
    with output.open("x") as report:
        report.write("# Imported EEG · local wallet trial\n\n")
        report.write(
            "Random run order. All amounts use simulated XLM. No ledger submissions.\n\n"
        )
        report.write("| Run | UTC | Operation | XLM | Outcome | Authorization digest |\n")
        report.write("| ---: | --- | --- | ---: | --- | --- |\n")
        for i, person in enumerate(people, 1):
            with TemporaryDirectory() as temp:
                directory = prepare_session(Path(temp).resolve(), person)
                session = root / str(i)
                config = {
                    "NOHA_TRIAL": "1",
                    "NOHA_TESTNET": "0",
                    "NOHA_RECORDINGS": str(directory),
                }
                with patch.dict(os.environ, config), patch.object(replay, "ROOT", session):
                    os.environ.pop("NOHA_VAULT_DIR", None)
                    with TestClient(
                        replay.create_app(), base_url=ORIGIN, headers=headers
                    ) as client:
                        outcome = trial(client)
                (journal,) = (session / ".cache" / "replay-transactions").glob("*.md")
                for row in journal.read_text().splitlines():
                    if row.startswith("| 20"):
                        report.write(f"| {i} {row}\n")
                report.flush()
                totals[outcome] += 1
        report.write("\n")
        for key in ("verified", "unlock refused", "approval refused"):
            report.write(f"- {totals[key]} {key}\n")
    return output


if __name__ == "__main__":
    print(run())
