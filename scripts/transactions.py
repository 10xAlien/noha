"""Render the public test ledger from archived receipts and verify its coverage."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from stellar_sdk import CreateAccount, Network, SorobanServer, TransactionEnvelope, xdr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "TRANSACTIONS.md"
EXPLORER = "https://stellar.expert/explorer/testnet/tx/"
RUNS = {
    "testnet-archive": (
        "Shared deployment",
        "Four Wasm uploads and three shared instances. Each test wallet uses the account Wasm separately.",
    ),
    "first-payment": ("First payment", "Disposable signing key without an EEG gate."),
    "intermediate": (
        "Recovered intermediate run",
        "The runner left no final report. Contract events revealed the wallet. The signatures and transactions are verifiable. The unlock input is unknown.",
    ),
    "expiry": (
        "Expiry and renewal",
        "Synthetic embeddings. The expired payment carried a valid signature and arrived 100 seconds after the prior heartbeat. The policy window was 90 seconds.",
    ),
    "eeg": (
        "EEG replay",
        "Public PhysioNet recordings and simulated blink responses. Independent 20-second EEG probes unlocked the heartbeat and payment signatures five seconds apart. The chain cannot attest to the sensor or wearer.",
    ),
    "console": (
        "Browser payment with cross-day EEG",
        "The landing page opened enrollment for OpenNeuro participant 46. After backup recovery, minute 4 of the return visit unlocked the vault and signed the heartbeat. Minute 5 signed the payment. The browser downloaded the four signed wallet envelopes. The local balance stayed at 500 simulated XLM and the vault locked.",
    ),
    "muse-console": (
        "Browser payment with Muse 2 recordings",
        "Chrome replayed HEROIC participant 5. Visit 2 supplied the enrollment recordings. Visit 4 recording A unlocked the vault and signed the heartbeat. Recording B signed a 0.25 test XLM return to the fee payer. Both approvals used the same enrolled commitment.",
    ),
    "guarded": (
        "Guarded account with delegated spending and revocation",
        "A disposable agent paid the fee payer as its only merchant. A second payment crossed both spending thresholds and required the agent, a synthetic ML-DSA-44 signer and a software WebAuthn owner. The owner and guardian revoked the agent. A signed 0.10 test XLM escalation passed simulation before revocation and failed afterward. The owner and ML-DSA signer returned the remaining balance. This exercise used no EEG.",
    ),
    "muse-v4-console": (
        "Browser payment with the single-date Muse v4 profile",
        "Chrome replayed HEROIC participant 5. The model and vault used Visit 2 alone. After restore, Visit 4 A unlocked the vault and signed the heartbeat. Visit 4 B signed the return of 0.10 test XLM to the fee payer.",
    ),
}
ACTIONS = {
    "verifierUpload": "Upload ML-DSA verifier Wasm",
    "verifierDeploy": "Deploy ML-DSA verifier",
    "presenceUpload": "Upload presence policy Wasm",
    "presenceDeploy": "Deploy presence policy",
    "spendingUpload": "Upload spending policy Wasm",
    "spendingDeploy": "Deploy spending policy",
    "accountUpload": "Upload smart account Wasm",
    "deploy": "Create test wallet",
    "heartbeat": "Refresh presence for rule 1",
    "payment": "Wallet returns 1 test XLM to payer",
    "invalidSignature": "Attempt 1 test XLM with a damaged signature",
    "expired": "Attempt 1 test XLM after presence expired",
    "renewal": "Refresh expired presence",
    "restored": "Wallet returns final 1 test XLM to payer",
    "Upload guarded": "Upload Guarded v2 Wasm",
    "Deploy guarded": "Create Guarded v2 account",
    "agent": "Agent pays 0.10 test XLM under rule 3",
    "escalate": "Three factors approve 0.50 test XLM under rule 4",
    "revoke": "Owner and guardian revoke agent under rule 8",
    "sweep": "Owner and ML-DSA signer return 0.40 test XLM under rule 2",
}


def read(stem: str) -> dict:
    record = json.loads((ROOT / "deployments" / f"{stem}.json").read_text())
    if record["network"] != "testnet":
        raise ValueError("Expected testnet receipts")
    return record


def verify(rpc: SorobanServer, row: dict, payer: str, seq: int | None, info: dict) -> None:
    """Recompute the network hash, verify inclusion, fee and source, and inspect funding."""
    item = rpc.get_transaction(row["hash"])
    if not item.envelope_xdr or not item.result_xdr or item.create_at is None:
        raise ValueError(f"Archived transaction unavailable at RPC: {row['hash']}")
    tx = TransactionEnvelope.from_xdr(item.envelope_xdr, Network.TESTNET_NETWORK_PASSPHRASE)
    charged = xdr.TransactionResult.from_xdr(item.result_xdr).fee_charged.int64
    if (
        tx.hash_hex() != row["hash"]
        or item.ledger != row["ledger"]
        or item.status.value != row["status"]
        or int(item.create_at) != row["createdAt"]
        or str(charged) != row["feeStroops"]
        or (
            item.envelope_xdr != row["envelope"]
            if "envelope" in row
            else len(tx.to_xdr_object().to_xdr_bytes()) != row["envelopeBytes"]
        )
    ):
        raise ValueError(f"Transaction mismatch: {row['hash']}")
    source = tx.transaction.source.account_id
    if seq is not None:
        if source != payer or tx.transaction.sequence != seq:
            raise ValueError("Unexpected sequence or payer")
    else:
        (op,) = tx.transaction.operations
        if (
            source != info["fundingSource"]
            or not isinstance(op, CreateAccount)
            or op.destination != payer
            or op.starting_balance != info["startingTestXlm"]
        ):
            raise ValueError("Unexpected account funding")


def render(rpc: SorobanServer | None = None) -> str:
    """Render one chronological section per payer, including external faucet transactions."""
    infrastructure = read("infrastructure")
    seen = set()
    covered_payers = set()
    failed = fees = faucet = 0
    sections = []
    for name, (title, description) in RUNS.items():
        report = read(name)
        if name == "testnet-archive":
            payers = {v["deployer"] for v in report["contracts"].values()}
            (payer,) = payers
            details = infrastructure["shared"]
            for step, r in details.items():
                contract = report["contracts"][
                    step.removesuffix("Upload").removesuffix("Deploy")
                ]
                if (
                    r["hash"]
                    != contract["uploadTxHash" if step.endswith("Upload") else "deployTxHash"]
                ):
                    raise ValueError("Deployment hash mismatch")
        else:
            payer = report["payer"]
            details = report["receipts"]
        info = infrastructure["payers"][payer]
        covered_payers.add(payer)
        start = info["funding"]["ledger"] << 32
        if start + len(details) != int(info["lastSequence"]):
            raise ValueError("Missing submissions")
        lines = [f"## {title}", "", description, "", f"- Test payer `{payer}`"]
        if "wallet" in report:
            lines.append(f"- Wallet `{report['wallet']}`")
        lines += [
            f"- [Archived receipts](../deployments/{name}.json)",
            "",
            "| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |",
            "| ---: | --- | ---: | --- | --- | ---: | --- |",
        ]
        for i, (step, row) in enumerate([("faucet", info["funding"]), *details.items()]):
            txid = row["hash"]
            status = row["status"]
            expected = "FAILED" if step in ("invalidSignature", "expired") else "SUCCESS"
            if txid in seen or len(bytes.fromhex(txid)) != 32 or status != expected:
                raise ValueError("Duplicate, malformed or unexpected receipt")
            seen.add(txid)
            if rpc:
                verify(rpc, row, payer, start + i if i else None, info)
            if step == "faucet":
                action = f"Friendbot creates payer with {info['startingTestXlm']} test XLM"
                faucet += int(row["feeStroops"])
            elif name in ("muse-console", "muse-v4-console") and step in ("fund", "payment"):
                amount = "0.25" if name == "muse-console" else "0.10"
                if report["transfer"] != {"recipient": payer, "amount": amount}:
                    raise ValueError("Unexpected Muse payment")
                action = (
                    f"Payer funds wallet with {amount} test XLM"
                    if step == "fund"
                    else f"Wallet returns {amount} test XLM to payer"
                )
            elif step == "fund":
                deposit = 1 if name in ("eeg", "console", "guarded") else 2
                action = f"Payer funds wallet with {deposit} test XLM"
            elif name == "guarded" and step == "heartbeat":
                action = "Refresh Guarded presence under rule 0"
            else:
                action = ACTIONS[step]
            failed += int(status == "FAILED")
            fees += int(row["feeStroops"])
            time = datetime.fromtimestamp(row["createdAt"], ZoneInfo("Africa/Lagos"))
            lines.append(
                f"| {len(seen)} | {time:%Y-%m-%d %H:%M:%S} | {row['ledger']} | {action} | {status} | {row['feeStroops']} | [`{txid}`]({EXPLORER}{txid}) |"
            )
        sections.extend([*lines, ""])
    if covered_payers != set(infrastructure["payers"]):
        raise ValueError("Missing archived payer from transaction journal")
    return "\n".join(
        [
            "# Noha test transactions",
            "",
            "The [local wallet journal](UNIFIED_TRANSACTIONS.md) records offline Muse v7 and Guarded V2 approvals. The testnet counts below cover earlier public ledger runs.",
            "",
            f"**{len(seen)} Stellar testnet transactions** across {len(RUNS)} disposable accounts. {len(seen) - failed} succeeded and {failed} failed as expected. All amounts are test assets. Failed transfers moved no XLM to the recipient and still incurred fees.",
            "",
            f"The test payers incurred {fees - faucet:,} stroops. The {len(RUNS)} Friendbot creation transactions incurred another {faucet:,} stroops. Total fees were {fees:,} stroops.",
            "",
            "Each section starts with the faucet transaction. All subsequent operations use the named test payer. The table includes ledger submissions, including the failed controls. Simulations, local denials, read-only checks and the idempotent deployment check produced no transactions.",
            "",
            "The [funding and deployment receipts](../deployments/infrastructure.json) include each payer’s last observed sequence number. The sequence from account creation through the final submission has no gaps. Contract events and transaction history identified the additional intermediate run. No private keys or EEG samples are included.",
            "",
            "Run `make verify-archive` offline to check the wallet signatures and this document. Run `make verify-testnet` to check the archived ledger against Stellar RPC while its history is available. Run `make transactions` to regenerate this snapshot offline. New runs write to `deployments/transactions.local.md`. See [verification details](INTENT.md) and [contract addresses](onchain.md). [Local simulations](LOCAL_TRANSACTIONS.md) and [integration tests](INTEGRATION_TRANSACTIONS.md) have separate logs.",
            "",
            *sections,
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        if OUT.read_text() != render():
            raise SystemExit("Document differs from archived receipts")
        print("Verified Markdown against archived receipt metadata only")
    elif args.verify:
        with SorobanServer("https://soroban-testnet.stellar.org") as server:
            if OUT.read_text() != render(server):
                raise SystemExit("Document differs from public receipts")
        print("Verified the full Markdown transaction ledger")
    else:
        OUT.write_text(render())
