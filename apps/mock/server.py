"""Single local UI rehearsal. No recording, credentials, signing or chain access."""

import asyncio
import math
from time import time_ns
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from noha import protocol as p
from starlette.exceptions import HTTPException as HTTPError
from starlette.middleware.base import RequestResponseEndpoint as CallNext
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response

ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
CHANNELS = ("AF7", "AF8", "TP9", "TP10")
AGENT = p.AgentRequest(
    id="demo-order", merchant="Orbit Books", amount="14.00", asset="XLM", reason="Over budget"
)
OWNER = p.Source(kind="replay", subjectId="mock-owner")
OTHER = p.Source(kind="replay", subjectId="mock-other")


def now() -> int:
    return time_ns() // 1_000_000


def event(kind: str, data: object, ts: int) -> p.Event:
    """Validate the exact wire representation before it enters the stream."""
    return p.events.validate_python({"mode": "mock", "type": kind, "data": data, "ts": ts})


class Demo:
    def __init__(self) -> None:
        self.source = OWNER
        self.enrollment = p.Enrollment(mode="mock", state="idle", progress=0)
        self.presence = p.Presence(state="ACQUIRING", since=now())
        self.pending = True
        self.last: int | None = None
        self.serial = 0
        self.intents: dict[str, str] = {}
        self.listeners: set[asyncio.Queue[p.Event]] = set()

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

    def require_present(self) -> None:
        if self.presence.state != "PRESENT":
            raise HTTPException(409, "Simulated presence required")

    def pulse(self) -> None:
        self.last = now()
        self.emit(
            "chain.heartbeat",
            {"lastAt": self.last, "nextAt": self.last + 30000, "windowSeconds": 90},
        )


def signals(tick: int, ts: int, present: p.Presence) -> list[p.Event]:
    """One deterministic 250 ms block. Values are illustrative fixtures."""
    off = present.reason == "headset_off"
    quality = 0.0 if off else 0.93 + math.sin(tick / 5) * 0.04
    channels = {
        name: [
            0.0
            if off
            else round(9 * math.sin((tick * 32 + j) * (0.48 + i / 45)) + 2 * math.cos(j), 3)
            for j in range(32)
        ]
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
        output += [
            event(
                "eeg.quality",
                {"perChannel": dict.fromkeys(CHANNELS, quality), "overall": quality},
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
        demo.source = source
        demo.enrollment = p.Enrollment(mode="mock", state="idle", progress=0)
        demo.transition("ACQUIRING")
        return p.Sources(mode="mock", sources=[source])

    @app.post("/enroll/start")
    async def start() -> p.Enrollment:
        demo.transition("ACQUIRING")
        demo.enrollment = p.Enrollment(mode="mock", state="collecting", progress=0.5)
        return demo.enrollment

    @app.get("/enroll/status")
    async def status() -> p.Enrollment:
        return demo.enrollment

    @app.post("/enroll/finish")
    async def finish() -> p.Enrollment:
        if demo.enrollment.state != "collecting":
            raise HTTPException(409, "Start enrollment first")
        demo.enrollment = p.Enrollment(mode="mock", state="enrolled", progress=1)
        return demo.enrollment

    @app.post("/liveness/challenge")
    async def challenge() -> p.Prompt:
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

    @app.post("/mock/headset-off")
    async def headset_off() -> p.Response:
        demo.transition("DEGRADED", "poor_contact")
        demo.transition("LOCKED", "headset_off")
        return p.Response(mode="mock")

    @app.get("/account")
    async def account() -> p.Account:
        return p.Account(
            mode="mock",
            address=None,
            signers=["mock-neural"],
            rules=["everyday"],
            balances={"XLM": "100.00"},
            lastHeartbeat=demo.last,
        )

    @app.post("/intents")
    async def intent(body: p.Intent) -> p.Built:
        if len(demo.intents) >= 32:
            raise HTTPException(429, "Reset the mock session")
        key = demo.next_id("intent")
        demo.intents[key] = "built"
        demo.emit("chain.tx", {"intentId": key, "status": "built"})
        return p.Built(
            mode="mock",
            intentId=key,
            summary=f"Simulate {body.kind} {body.params}",
            requiredFactors=["neural"],
        )

    @app.post("/intents/{key}/approve")
    async def approve(key: str) -> p.Approval:
        demo.require_present()
        if demo.intents.get(key) != "built":
            raise HTTPException(409, "Expected a new intent")
        demo.intents[key] = "signed"
        demo.emit("chain.tx", {"intentId": key, "status": "signed"})
        return p.Approval(mode="mock", signatureRef=demo.next_id("approval"))

    @app.post("/intents/{key}/submit")
    async def submit(key: str) -> p.Submitted:
        demo.require_present()
        if demo.intents.get(key) != "signed":
            raise HTTPException(409, "Expected an approved intent")
        del demo.intents[key]
        for step in ("submitted", "success"):
            demo.emit("chain.tx", {"intentId": key, "status": step})
        return p.Submitted(mode="mock", txHash=None)

    @app.post("/credential/reissue")
    async def reissue() -> p.Reissued:
        demo.require_present()
        demo.transition("LOCKED")
        return p.Reissued(mode="mock", credentialId=demo.next_id("credential"))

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
                "detail": "Scripted mock scenario",
            },
        )
        if scenario in ("impostor", "replay", "synthetic", "edited"):
            demo.transition(
                "LOCKED", "mismatch" if scenario == "impostor" else "challenge_failed"
            )
        else:
            demo.emit(
                "chain.tx", {"intentId": key, "status": "failed", "error": "Mock refusal"}
            )
        demo.emit(
            "attack.step",
            {
                "runId": key,
                "scenario": scenario,
                "step": "finish",
                "status": "blocked",
                "detail": "Simulated refusal only",
            },
        )
        return p.Run(mode="mock", runId=key)

    @app.get("/agent/requests")
    async def requests() -> p.Requests:
        return p.Requests(mode="mock", requests=[AGENT] if demo.pending else [])

    @app.post("/agent/requests/{key}/{decision}")
    async def resolve(key: str, decision: Literal["approve", "deny"]) -> p.Resolution:
        if key != AGENT.id or not demo.pending:
            raise HTTPException(404, "Unknown request")
        if decision == "approve":
            demo.require_present()
        demo.pending = False
        return p.Resolution(mode="mock", id=key, decision=decision)

    @app.websocket("/ws")
    async def feed(ws: WebSocket) -> None:
        if ws.headers.get("origin") not in [None, *ORIGINS]:
            await ws.close(code=1008)
            return
        await ws.accept()
        queue: asyncio.Queue[p.Event] = asyncio.Queue(maxsize=64)
        demo.listeners.add(queue)
        try:
            queue.put_nowait(
                event(
                    "system.mode",
                    {
                        "mode": "mock",
                        "labels": ["Synthetic EEG", "Simulated liveness", "No transactions"],
                    },
                    now(),
                )
            )
            queue.put_nowait(event("presence.state", demo.presence, now()))
            if demo.pending:
                queue.put_nowait(event("agent.request", AGENT, now()))
            tick = 0
            while True:
                if demo.presence.state == "PRESENT" and (
                    demo.last is None or now() - demo.last >= 30000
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
