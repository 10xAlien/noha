"""Typed routes for the single-user local replay service."""

import os
from pathlib import Path
from secrets import token_hex

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from services.attacks import fixtures

from . import protocol as p
from .loopback import ORIGIN
from .recordings import Recordings
from .replay_vault import AgentOrder, ClearVault, ImportKit, ReplayVault
from .vault.session_store import SessionStore


def attach(
    app: FastAPI,
    journal: Path,
    recordings: Recordings | None = None,
    *,
    guarded: bool = False,
    headset: bool = False,
) -> ReplayVault:
    path = os.environ.get("NOHA_VAULT_DIR")
    store = SessionStore(Path(path)) if path is not None else None
    vault = ReplayVault(
        Recordings() if recordings is None else recordings,
        journal,
        store,
        guarded=guarded,
        headset=headset,
    )
    router = APIRouter(prefix="/vault")

    @router.get("")
    def state() -> p.VaultSnapshot:
        return vault.snapshot()

    @router.post("/preview")
    def preview(body: p.DayOne) -> p.EnrollmentQuality:
        return vault.preview(body)

    def require_localhost(request: Request) -> None:
        if request.headers.get("origin") != ORIGIN:
            raise HTTPException(403, f"Open Noha at {ORIGIN} to use a passkey.")

    @router.post("/controls/{scenario}")
    def run_control(scenario: p.Scenario) -> p.Attack:
        return fixtures.run(scenario, token_hex(16))

    @router.post("/guarded/{key}")
    def guarded_check(key: str, body: p.VaultChange) -> dict[str, str | int | list[str]]:
        return vault.contract_check(body, key)

    @router.post("/export")
    def export(body: p.VaultChange) -> dict[str, str]:
        return vault.export(body)

    @router.post("/import")
    def recover(body: ImportKit) -> p.VaultSnapshot:
        return vault.change("import", body)

    @router.post("/erase")
    def erase(body: ClearVault) -> p.VaultSnapshot:
        return vault.change("erase", body)

    @router.post("/request")
    def order(body: AgentOrder) -> p.VaultSnapshot:
        return vault.change("request", body)

    @router.post("/revoke")
    def revoke(body: p.VaultChange) -> p.VaultSnapshot:
        return vault.change("revoke", body)

    @router.post("/registration")
    def registration(body: p.VaultChange, request: Request) -> Response:
        require_localhost(request)
        return Response(vault.options(body), media_type="application/json")

    @router.post("/register")
    def register(body: p.Registration, request: Request) -> p.VaultSnapshot:
        require_localhost(request)
        return vault.change("register", body)

    @router.post("/challenge")
    def challenge(body: p.LocalTransfer) -> Response:
        return Response(vault.options(body), media_type="application/json")

    @router.post("/enroll")
    def enroll(body: p.DayOne) -> p.VaultSnapshot:
        return vault.change("enroll", body)

    @router.post("/unlock")
    def unlock(body: p.ReturnReading) -> p.VaultSnapshot:
        return vault.change("unlock", body)

    @router.post("/lock")
    def lock(body: p.VaultChange) -> p.VaultSnapshot:
        return vault.change("lock", body)

    @router.post("/freeze")
    def freeze(body: p.VaultChange) -> p.VaultSnapshot:
        return vault.change("freeze", body)

    @router.post("/resume")
    def resume(body: p.VaultChange) -> p.VaultSnapshot:
        return vault.change("resume", body)

    @router.post("/restore")
    def restore(body: p.VaultChange) -> p.VaultSnapshot:
        return vault.change("restore", body)

    @router.post("/reissue")
    def reissue(body: p.ReadingMinute) -> p.VaultSnapshot:
        return vault.change("reissue", body)

    @router.post("/sign")
    def sign(body: p.LocalTransfer) -> p.VaultSnapshot:
        return vault.change("sign", body)

    @router.post("/deny")
    def deny(body: p.DenyOrder) -> p.VaultSnapshot:
        return vault.change("deny", body)

    @router.post("/merchant")
    def merchant(body: p.LocalMerchant) -> p.VaultSnapshot:
        return vault.change("merchant", body)

    @router.get("/receipts/{key}")
    def download(key: str, request: Request) -> JSONResponse:
        if (
            not vault.headset
            and request.headers.get("sec-fetch-site") == "cross-site"
            and request.headers.get("sec-fetch-mode") != "navigate"
        ):
            raise HTTPException(403, "Use the local wallet to download a receipt.")
        receipt = vault.receipt(key)
        return JSONResponse(
            receipt.model_dump(),
            headers={
                "Content-Disposition": f'attachment; filename="noha-{receipt.instruction.kind}-{receipt.digest[:12]}.json"',
                "X-Content-Type-Options": "nosniff",
            },
        )

    app.include_router(router)
    return vault
