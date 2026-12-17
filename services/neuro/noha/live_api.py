"""Consent-bound, single-tab LSL sessions. Each review binds one local payment."""

import asyncio
import logging
import os
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path
from secrets import compare_digest
from time import monotonic
from typing import Literal, Protocol

from cryptography.exceptions import InvalidSignature
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .live import LiveError
from .live_payment import SESSION_STROOPS, LiveInstruction, LiveReceipt, Payment
from .live_vault import configured_store
from .loopback import ORIGINS
from .vault.signing import Signature

type State = dict[str, object]
TIMEOUT = 5


class Monitor(Protocol):
    @property
    def persistent(self) -> bool: ...
    def start(self, name: str, *, consent: bool) -> State: ...
    def enroll(self, *, save: bool = False) -> State: ...
    def unlock(self) -> State: ...
    def submit(self, digest: bytes) -> State: ...
    def consume(self, digest: bytes) -> Signature: ...
    def snapshot(self) -> State: ...
    def stop(self) -> State: ...


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["connect", "status", "enroll", "unlock", "approve", "confirm", "stop"]
    name: str = Field(default="", max_length=128, pattern=r"^[\w.(): @+\-]*$")
    consent: bool = False
    save: bool = False
    payment: Payment | None = None
    proofId: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class Session:
    """All methods run serially on the server event loop, including lease expiry."""

    def __init__(self, monitor: Monitor, log: Path, clock: Callable[[], float]) -> None:
        self.monitor = monitor
        self.log = log
        self.clock = clock
        self.owner = ""
        self.until = 0.0
        self.pending: bytes | None = None
        self.receipt: str | None = None
        self.order: LiveInstruction | None = None
        self.available = SESSION_STROOPS

    def record(self, outcome: str) -> None:
        if self.pending is None or self.order is None:
            return
        self.log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW
        with os.fdopen(os.open(self.log, flags, 0o600), "a", encoding="utf-8") as file:
            stamp = datetime.now(UTC).isoformat(timespec="milliseconds")
            file.write(
                f"- {stamp} · {self.order.party} · {self.order.amount} local XLM · {outcome} · `{self.pending.hex()}`\n"
            )
            file.flush()
            os.fsync(file.fileno())

    def stop(self) -> None:
        if self.owner:
            self.owner = ""
            self.monitor.stop()
            try:
                self.record("cancelled")
            finally:
                self.pending = self.receipt = self.order = None
                self.available = SESSION_STROOPS

    def expire(self) -> None:
        if self.owner and self.clock() >= self.until:
            self.stop()

    def dispatch(self, token: str, cmd: Command) -> State:
        self.expire()
        signed: LiveReceipt | None = None
        if "payment" in cmd.model_fields_set and (cmd.action != "approve" or not cmd.payment):
            raise LiveError("Choose the payment before starting a review.")
        if (cmd.save and cmd.action != "enroll") or (
            cmd.proofId is not None and cmd.action != "confirm"
        ):
            raise LiveError("Check the live action and request.")
        if cmd.action == "connect":
            if self.owner or not cmd.consent or not cmd.name.strip():
                raise LiveError("Stop the active session or check consent and the stream name.")
            self.owner = token
            try:
                self.monitor.start(cmd.name, consent=True)
            except Exception:
                self.stop()
                raise
        if not compare_digest(self.owner, token):
            raise LiveError("This tab has no active headset session. Connect again.")
        self.until = self.clock() + TIMEOUT
        if cmd.action == "stop":
            self.stop()
            return {"phase": "off"}
        state = self.monitor.snapshot()
        if state["phase"] in ("locked", "off"):
            self.receipt = None
        if self.pending is not None and state["phase"] in ("locked", "off", "enrolled"):
            self.record("refused")
            self.pending = None
        if self.pending is None and self.receipt is None:
            self.order = None
        if cmd.action == "enroll":
            if self.pending is not None or state["enrolled"]:
                raise LiveError("Stop this session before enrolling again.")
            if cmd.save != self.monitor.persistent:
                raise LiveError("Confirm storage consent for this enrollment.")
            state = self.monitor.enroll(save=cmd.save)
        elif cmd.action == "unlock":
            if self.pending is not None or not self.monitor.persistent:
                raise LiveError("Unlock requires a saved enrollment.")
            state = self.monitor.unlock()
        elif cmd.action == "approve":
            key = state["commitment"]
            if (
                self.pending is not None
                or not isinstance(key, str)
                or not state["enrolled"]
                or not state["unlocked"]
            ):
                raise LiveError("An enrolled signer and a new review are required.")
            # Older local clients request the original one-XLM exercise.
            payment = cmd.payment or Payment(recipient="Ada", amount="1.00")
            self.order = payment.prepare(key, self.available)
            digest = self.order.digest()
            self.receipt = None
            self.pending = digest
            self.record("requested")
            try:
                state = self.monitor.submit(digest)
            except LiveError:
                self.record("refused")
                self.pending = None
                raise
        elif cmd.action == "confirm":
            digest = self.pending
            if (
                digest is None
                or self.order is None
                or self.order.digest() != digest
                or state["commitment"] != self.order.commitment
                or not state["verified"]
                or not cmd.proofId
                or not compare_digest(cmd.proofId, digest.hex())
            ):
                raise LiveError("Finish a fresh identity and blink check first.")
            try:
                proof = self.monitor.consume(digest)
                signed = LiveReceipt.issue(self.order, proof)
            except (InvalidSignature, ValueError, LiveError):
                self.record("refused")
                raise LiveError("Verification failed. Review a fresh request.") from None
            else:
                self.record("verified")
                self.receipt = digest.hex()
                self.available -= self.order.stroops
            finally:
                self.pending = None
            state = self.monitor.snapshot()
        return {
            **state,
            "persistent": self.monitor.persistent,
            "receipt": self.receipt,
            "availableStroops": self.available,
            "payment": self.order.model_dump() if self.order else None,
            "signedReceipt": signed.model_dump() if signed else None,
            "pending": self.pending is not None,
            "proofId": self.pending.hex() if self.pending and state["verified"] else None,
        }


def create_app(
    monitor: Monitor | None = None,
    log: Path = Path(".cache/live/transactions.md"),
    clock: Callable[[], float] = monotonic,
) -> FastAPI:
    if monitor is None:
        from .awake import LiveMonitor

        monitor = LiveMonitor(store=configured_store())
    session = Session(monitor, log, clock)

    async def guard() -> None:
        while True:
            await asyncio.sleep(0.25)
            # Expiry clears the monitor before journaling. A disk failure must not
            # disable automatic cancellation for the next session.
            try:
                session.expire()
            except OSError:
                logging.getLogger(__name__).error("Could not journal a local session expiry.")

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        task = asyncio.create_task(guard())
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            session.stop()

    app = FastAPI(lifespan=lifespan, openapi_url=None)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ORIGINS,
        allow_methods=["POST"],
        allow_headers=["Content-Type", "X-Noha-Session"],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    headers = {"Cache-Control": "no-store"}

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, __: RequestValidationError) -> JSONResponse:
        return JSONResponse({"error": "Check the stream name and request."}, 422, headers)

    @app.get("/health")
    async def health() -> State:
        return {"mode": "live", "persistent": session.monitor.persistent}

    @app.post("/live")
    async def live(request: Request, cmd: Command) -> JSONResponse:
        token = request.headers.get("x-noha-session", "")
        if (
            request.headers.get("origin") not in ORIGINS
            or len(token) != 32
            or not token.isascii()
            or not token.isalnum()
        ):
            return JSONResponse({"error": "Open this app from localhost."}, 403, headers)
        try:
            return JSONResponse(session.dispatch(token, cmd), headers=headers)
        except LiveError as exc:
            return JSONResponse({"error": str(exc)}, 409, headers)
        except OSError:
            with suppress(OSError):
                session.stop()
            return JSONResponse(
                {"error": "Check the local journal and reconnect."}, 503, headers
            )

    return app
