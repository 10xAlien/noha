"""Local controls with separate, disposable testnet receipts. No wearer credentials."""

import asyncio
import json
import os
import re
from pathlib import Path
from secrets import token_hex

from fastapi import FastAPI, HTTPException
from noha import protocol as p

from . import fixtures

ROOT = Path(__file__).resolve().parents[2]
DETAILS: dict[p.Scenario, str] = {
    "forged_signature": "The account received a deliberately invalid test signature.",
    "signature_replay": "The original payment succeeded. The second used its spent nonce.",
    "stale_heartbeat": "The test wallet stopped renewing and its 90-second window expired.",
    "fee_payer": "Simulated quantum key break. Only the disposable fee payer signed.",
}


def receipt(local: p.Attack, lines: bytes, success: bool) -> p.Attack:
    """Never turn a prepared hash, simulation or network outage into a confirmed refusal."""
    status = ""
    for raw in lines.splitlines():
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if (
            not isinstance(row, dict)
            or row.get("scenario") != local.scenario
            or not isinstance(row.get("hash"), str)
            or not re.fullmatch("[0-9a-f]{64}", row["hash"])
        ):
            continue
        if local.hash and row["hash"] != local.hash:
            success = False
            break
        local.hash = row["hash"]
        status = row.get("status")
    detail = DETAILS.get(
        local.scenario, local.detail + " The wallet received no owner signature."
    )
    if not success or status not in ("FAILED", "SUCCESS") or local.status != "blocked":
        local.status = "error"
        local.detail = (
            "Submission unconfirmed. Check the hash before retrying."
            if local.hash
            else "No testnet receipt. Check RPC and Friendbot, then retry."
        )
    elif status == "SUCCESS":
        local.status = "accepted"
        local.detail = detail + " Stellar recorded SUCCESS. Review the unexpected result."
    else:
        local.detail = detail + " Stellar recorded FAILED."
    return local


async def run(scenario: p.Scenario) -> p.Attack:
    local = await asyncio.to_thread(fixtures.run, scenario, token_hex(16))
    lines = bytearray()
    try:
        child = await asyncio.create_subprocess_exec(
            "node",
            "packages/sdk/src/smoke.mts",
            "--lab",
            scenario,
            cwd=ROOT,
            env={"PATH": os.environ["PATH"], "NOHA_DEMO": os.getenv("NOHA_DEMO", "0")},
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            assert child.stdout
            async with asyncio.timeout(420):
                async for line in child.stdout:
                    lines.extend(line)
                code = await child.wait()
        finally:
            if child.returncode is None:
                child.kill()
                await child.wait()
    except (TimeoutError, OSError):
        code = 1
    return receipt(local, bytes(lines), code == 0)


def attach(app: FastAPI) -> None:
    # Serialize sequence numbers for this installation's dedicated lab payer.
    pending = asyncio.Lock()

    @app.post("/vault/attacks/{scenario}")
    async def attempt(scenario: p.Scenario) -> p.Attack:
        if pending.locked():
            raise HTTPException(409, "Wait for the current testnet attempt to finish.")
        async with pending:
            return await run(scenario)
