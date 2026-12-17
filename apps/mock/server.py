"""Single local UI rehearsal. No recording, credentials, signing or chain access."""

import asyncio
import math
import os
from decimal import Decimal
from time import time_ns
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from noha import protocol as p
from noha.allowance import WINDOW_SECONDS, Transfer, fresh
from noha.loopback import ORIGINS
from starlette.exceptions import HTTPException as HTTPError
from starlette.middleware.base import RequestResponseEndpoint as CallNext
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response

from services.attacks import fixtures as controls

from .agent import Agent
from .wallet import Wallet

CHANNELS = ("AF7", "AF8", "TP9", "TP10")
AGENT = p.AgentRequest(
    id="demo-order",
    merchant="Northwind Air",
    amount="86.00",
    asset="XLM",
    reason="Flight change fee",
)
OWNER = p.Source(kind="replay", subjectId="mock-owner")
OTHER = p.Source(kind="replay", subjectId="mock-other")
INTERVAL_MS = 30_000


def now() -> int:
    return time_ns() // 1_000_000


def event(kind: str, data: object, ts: int) -> p.Event:
    """Validate the exact wire representation before it enters the stream."""
    return p.events.validate_python({"mode": "mock", "type": kind, "data": data, "ts": ts})


class Demo:
    def __init__(self) -> None:
        self.serial = 0
        self.listeners: set[asyncio.Queue[p.Event]] = set()
        self.reset()

    def reset(self, *, empty: bool = False) -> None:
        self.source = OWNER
        self.wallet = Wallet(now(), empty=empty)
        self.enrollment = p.Enrollment(mode="mock", state="idle", progress=0)
        self.presence = p.Presence(state="ACQUIRING", since=now())
        self.alertness = p.Alertness(state="awake")
        self.pending = not empty and Agent().request(self.wallet, now(), AGENT) is not None
        self.last: int | None = None
        self.intents: dict[str, Transfer] = {}
        for listener in self.listeners:
            while not listener.empty():
                listener.get_nowait()
            self.greet(listener)

    def greet(self, queue: asyncio.Queue[p.Event]) -> None:
        ts = now()
        labels = ["Synthetic EEG", "Simulated liveness", "No transactions"]
        if reason := os.getenv("NOHA_FALLBACK"):
            labels.append(f"Fallback · {reason}")
        queue.put_nowait(event("system.mode", {"mode": "mock", "labels": labels}, ts))
        queue.put_nowait(event("alertness.state", self.alertness, ts))
        queue.put_nowait(event("presence.state", self.presence, ts))
        if self.last is not None:
            queue.put_nowait(event("chain.heartbeat", self.heartbeat(self.last), ts))
        if self.pending:
            queue.put_nowait(event("agent.request", AGENT, ts))

    def next_id(self, purpose: str) -> str:
        self.serial += 1
        return f"mock-{purpose}-{self.serial}"

    def emit(self, kind: str, data: object) -> None:
        message = event(kind, data, now())
        for listener in self.listeners:
            if listener.full():
                listener.get_nowait()
            listener.put_nowait(message)

    def transition(self, state: p.State, reason: p.Reason | None = None) -> None:
        self.presence = p.Presence(state=state, reason=reason, since=now())
        if state != "PRESENT":
            self.intents.clear()
        self.emit("presence.state", self.presence)

    def require_awake(self) -> None:
        if self.alertness.state != "awake":
            raise HTTPException(409, "Set the mock to awake and run a fresh blink challenge")

    def expire(self) -> None:
        if self.presence.state == "PRESENT" and not fresh(self.last, now()):
            self.transition("LOCKED", "no_signal")

    def require_present(self) -> None:
        self.require_awake()
        self.expire()
        if self.presence.state != "PRESENT":
            raise HTTPException(409, "Simulated presence required")

    @staticmethod
    def heartbeat(ts: int) -> p.Heartbeat:
        return p.Heartbeat(lastAt=ts, nextAt=ts + INTERVAL_MS, windowSeconds=WINDOW_SECONDS)

    def pulse(self) -> None:
        self.last = now()
        self.emit("chain.heartbeat", self.heartbeat(self.last))


def _sample(index: int, channel: int) -> float:
    # Independent, continuous oscillators make poor contact visible in the display fixture.
    t = index / 128
    carrier = 2 * math.pi * (9.25 + 0.28 * channel) * t
    envelope = 6.5 + 2.2 * math.sin(t * 4.3 + channel)
    fast = math.sin(2.38 * carrier + 0.7) + 0.65 * math.cos(3.77 * carrier)
    return round(
        envelope * math.sin(carrier + 0.7 * math.sin(12 * t))
        + 3 * math.sin(17 * t + channel)
        + (1.5 + channel * 0.32) * fast,
        3,
    )


def signals(tick: int, ts: int, present: p.Presence) -> list[p.Event]:
    """One deterministic 250 ms block. Values are illustrative fixtures."""
    off = present.reason in ("headset_off", "no_signal")
    quality = 0.0 if off else 0.93 + math.sin(tick / 5) * 0.04
    channels = {
        name: [0.0 if off else _sample(tick * 32 + j, i) for j in range(32)]
        for i, name in enumerate(CHANNELS)
    }
    output = [event("eeg.frame", {"fs": 128, "channels": channels}, ts)]
    if tick % 4 == 0:
        bands = {
            "delta": quality * 2,
            "theta": quality * 3,
            "alpha": quality * 8,
            "beta": quality * 4,
            "gamma": quality,
        }
        decision = {"PRESENT": "accept", "LOCKED": "reject"}.get(present.state, "pending")
        contacts = dict.fromkeys(CHANNELS, quality)
        if present.reason == "poor_contact":
            contacts["TP10"] = 0.4
        output += [
            event(
                "eeg.quality",
                {"perChannel": contacts, "overall": sum(contacts.values()) / len(contacts)},
                ts,
            ),
            event("eeg.bands", dict.fromkeys(CHANNELS, bands), ts),
            event(
                "auth.score",
                {
                    "confidence": 0.9 if decision == "accept" else 0.0,
                    "decision": decision,
                    "windows": tick // 4 + 1,
                },
                ts,
            ),
        ]
    return output


def create_app() -> FastAPI:
    app = FastAPI(title="Noha · MOCK", version="0")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    demo = Demo()

    @app.exception_handler(HTTPError)
    async def failed(_: Request, exc: HTTPError) -> JSONResponse:
        return JSONResponse({"mode": "mock", "detail": exc.detail}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse({"mode": "mock", "detail": "Invalid request"}, status_code=422)

    @app.middleware("http")
    async def local(request: Request, call_next: "CallNext") -> "Response":
        if request.headers.get("origin") not in [None, *ORIGINS]:
            return JSONResponse({"mode": "mock", "detail": "Origin denied"}, status_code=403)
        return await call_next(request)

    @app.get("/health")
    async def health() -> p.Health:
        return p.Health(mode="mock", engine=True, chain=False, data=False)

    @app.get("/sources")
    async def sources() -> p.Sources:
        return p.Sources(mode="mock", sources=[OWNER, OTHER])

    @app.post("/session/source")
    async def choose(source: p.Source) -> p.Sources:
        if source not in (OWNER, OTHER):
            raise HTTPException(404, "Unknown mock source")
        demo.require_awake()
        demo.source = source
        demo.enrollment = p.Enrollment(mode="mock", state="idle", progress=0)
        demo.transition("ACQUIRING")
        return p.Sources(mode="mock", sources=[source])

    @app.post("/enroll/start")
    async def start() -> p.Enrollment:
        demo.require_awake()
        if demo.presence.reason in ("headset_off", "poor_contact"):
            raise HTTPException(409, "Restore contact to enroll")
        demo.transition("ACQUIRING")
        demo.enrollment = p.Enrollment(mode="mock", state="collecting", progress=0.5)
        return demo.enrollment

    @app.get("/enroll/status")
    async def status() -> p.Enrollment:
        return demo.enrollment

    @app.post("/enroll/finish")
    async def finish() -> p.Enrollment:
        demo.require_awake()
        if demo.presence.reason in ("headset_off", "poor_contact", "mismatch"):
            raise HTTPException(409, "Restore contact to enroll")
        if demo.enrollment.state != "collecting":
            raise HTTPException(409, "Start enrollment first")
        demo.enrollment = p.Enrollment(mode="mock", state="enrolled", progress=1)
        return demo.enrollment

    @app.post("/liveness/challenge")
    async def challenge() -> p.Prompt:
        demo.require_awake()
        demo.transition("CHALLENGE")
        prompt = p.Prompt(
            mode="mock",
            challengeId=demo.next_id("blink"),
            pattern=[1, 2],
            deadline=now() + 6000,
        )
        demo.emit(
            "liveness.challenge",
            {"id": prompt.challengeId, "pattern": prompt.pattern, "deadline": prompt.deadline},
        )
        ok = demo.source == OWNER
        demo.emit(
            "liveness.result", {"id": prompt.challengeId, "passed": ok, "simulated": True}
        )
        if ok:
            demo.transition("PRESENT")
            demo.pulse()
        else:
            demo.transition("LOCKED", "mismatch")
        return prompt

    @app.post("/mock/reset")
    async def reset(empty: bool = False) -> p.Response:
        demo.reset(empty=empty)
        return p.Response(mode="mock")

    @app.post("/mock/alertness")
    async def alertness(new: p.Alertness) -> p.Response:
        if demo.alertness != new:
            demo.alertness = new
            demo.emit("alertness.state", new)
            if new.state == "awake":
                demo.transition("ACQUIRING")
            elif new.state == "drowsy":
                demo.transition("DEGRADED")
            else:
                demo.transition("LOCKED")
        return p.Response(mode="mock")

    @app.post("/mock/poor-contact")
    async def weak() -> p.Response:
        demo.require_awake()
        demo.transition("DEGRADED", "poor_contact")
        return p.Response(mode="mock")

    @app.post("/mock/headset-off")
    async def headset_off() -> p.Response:
        demo.transition("DEGRADED", "poor_contact")
        demo.transition("LOCKED", "headset_off")
        return p.Response(mode="mock")

    @app.get("/account")
    async def account() -> p.Account:
        return demo.wallet.snapshot(now(), demo.last)

    @app.post("/intents")
    async def intent(body: p.Intent) -> p.Built:
        demo.require_present()
        if len(demo.intents) >= 32:
            raise HTTPException(429, "Reset the mock session")
        transfer = Transfer.parse(body)
        demo.wallet.check(transfer, now())
        key = demo.next_id("intent")
        demo.intents[key] = transfer
        demo.emit("chain.tx", {"intentId": key, "status": "built"})
        return p.Built(
            mode="mock",
            intentId=key,
            summary=f"Simulate {transfer.amount} XLM to {transfer.party}",
            requiredFactors=["neural"],
        )

    @app.post("/intents/{key}/approve")
    async def approve(key: str) -> p.Approval:
        demo.require_present()
        transfer = demo.intents.get(key)
        if transfer is None or transfer.approved:
            raise HTTPException(409, "Expected a new intent")
        transfer.approved = True
        demo.emit("chain.tx", {"intentId": key, "status": "signed"})
        return p.Approval(mode="mock", signatureRef=demo.next_id("approval"))

    @app.post("/intents/{key}/submit")
    async def submit(key: str) -> p.Submitted:
        demo.require_present()
        transfer = demo.intents.get(key)
        if transfer is None or not transfer.approved:
            raise HTTPException(409, "Expected an approved intent")
        del demo.intents[key]
        demo.emit("chain.tx", {"intentId": key, "status": "submitted"})
        try:
            demo.wallet.pay(key, transfer, now())
        except HTTPException as exc:
            demo.emit("chain.tx", {"intentId": key, "status": "failed", "error": exc.detail})
            raise
        demo.emit("chain.tx", {"intentId": key, "status": "success"})
        return p.Submitted(mode="mock", txHash=None)

    @app.post("/credential/reissue")
    async def reissue() -> p.Reissued:
        demo.require_present()
        demo.wallet.credential_id = demo.next_id("credential")
        demo.wallet.issued_at = now()
        demo.transition("LOCKED")
        return p.Reissued(mode="mock", credentialId=demo.wallet.credential_id)

    @app.get("/metrics")
    async def metrics() -> p.Metrics:
        return p.Metrics(mode="mock", measurements={})

    @app.post("/attacks/{scenario}/run")
    async def attack(scenario: p.Scenario) -> p.Run:
        key = demo.next_id("run")
        demo.emit(
            "attack.step",
            {
                "runId": key,
                "scenario": scenario,
                "step": "start",
                "status": "running",
                "detail": "Running a fixed local check",
            },
        )
        result = await asyncio.to_thread(controls.run, scenario, key)
        demo.emit("attack.step", result)
        return p.Run(mode="mock", runId=key)

    @app.get("/agent/requests")
    async def requests() -> p.Requests:
        return p.Requests(mode="mock", requests=[AGENT] if demo.pending else [])

    @app.post("/agent/merchants")
    async def merchant(body: p.Merchant) -> p.Account:
        demo.require_present()
        demo.wallet.add_merchant(body.name)
        return await account()

    @app.post("/agent/requests/{key}/{decision}")
    async def resolve(key: str, decision: Literal["approve", "deny"]) -> p.Resolution:
        if key != AGENT.id or not demo.pending:
            raise HTTPException(404, "Unknown request")
        payment = Transfer(AGENT.merchant, Decimal(AGENT.amount))
        if decision == "approve":
            demo.require_present()
            if payment.party not in demo.wallet.allowlist:
                raise HTTPException(409, "Merchant outside allowlist")
            demo.wallet.pay(demo.next_id("agent"), payment, now(), agent=True)
        else:
            demo.wallet.record(key, "refused", payment, now(), "Agent request denied")
        demo.pending = False
        return p.Resolution(mode="mock", id=key, decision=decision)

    @app.websocket("/ws")
    async def feed(ws: WebSocket) -> None:
        if ws.headers.get("origin") not in [None, *ORIGINS]:
            await ws.close(code=1008)
            return
        await ws.accept()
        queue: asyncio.Queue[p.Event] = asyncio.Queue(maxsize=64)
        demo.expire()
        demo.listeners.add(queue)
        try:
            demo.greet(queue)
            tick = 0
            while True:
                demo.expire()
                if demo.presence.state == "PRESENT" and (
                    demo.last is None or now() - demo.last >= INTERVAL_MS
                ):
                    demo.pulse()
                while not queue.empty():
                    await ws.send_text(queue.get_nowait().model_dump_json(exclude_none=True))
                for item in signals(tick, now(), demo.presence):
                    await ws.send_text(item.model_dump_json(exclude_none=True))
                await asyncio.sleep(0.25)
                tick += 1
        except WebSocketDisconnect:
            pass
        finally:
            demo.listeners.discard(queue)

    return app
