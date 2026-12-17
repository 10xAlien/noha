"""Serve local EEG replay summaries, vault operations and recorded evidence."""

import asyncio
import json
import os
import sys
from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack, asynccontextmanager, suppress
from pathlib import Path
from secrets import compare_digest
from subprocess import DEVNULL, SubprocessError
from time import time_ns

import numpy as np
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from numpy.typing import NDArray
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response

from data.eegmmidb import DISPLAY_CHANNELS, SAMPLE_RATE, load_replay
from noha import protocol as p
from noha.history import external_history, historical, study
from services.attacks import load_controls

from . import muse_field
from .loopback import ORIGINS

ROOT = Path(__file__).resolve().parents[3]
PILOT = ROOT / "ml" / "metrics" / "baseline.json"
PAIRED = ROOT / "ml" / "metrics" / "metric.json"
CROSSDAY = ROOT / "ml" / "metrics" / "crossday.json"
SEALED = ROOT / "ml" / "metrics" / "sealed.json"
LONGTERM = ROOT / "ml" / "metrics" / "longterm.json"
HOLDOUT = ROOT / "ml" / "metrics" / "holdout.json"
STATS = (
    "eer",
    "genuine_trials",
    "impostor_trials",
    "far",
    "far_low",
    "far_high",
    "frr",
    "frr_low",
    "frr_high",
)
PILOT_KEYS = {f"baseline_{seconds}s_{stat}" for seconds in (4, 12) for stat in STATS}
PAIRED_KEYS = {
    f"{method}_{seconds}s_{stat}"
    for method in ("metric", "reference")
    for seconds in (4, 12, 20, 60)
    for stat in (*STATS, "eer_low", "eer_high")
}
LABELS = [
    "REPLAYED • PhysioNet EEGMMIDB S001R01 • eyes open",
    "T9/T10 proxies for TP9/TP10",
]
TRIAL_TIMEOUT = 120
WINDOW = 2 * SAMPLE_RATE
HOP = SAMPLE_RATE
TAPER = np.hanning(WINDOW)
FREQUENCIES = np.fft.rfftfreq(WINDOW, 1 / SAMPLE_RATE)
BANDS = {
    "delta": (1, 4),
    "theta": (4, 8),
    "alpha": (8, 13),
    "beta": (13, 30),
    "gamma": (30, 40),
}
type Summary = tuple[p.Quality, p.Channels[p.Bands]]


def summarize(samples: NDArray[np.float64]) -> Summary:
    """Measure non-flatness and band power in µV² for a complete two-second window."""
    if samples.shape != (len(DISPLAY_CHANNELS), WINDOW) or not np.isfinite(samples).all():
        raise ValueError("Expected a finite, four-channel EEG window")
    variation = np.mean(np.diff(samples, axis=1) != 0, axis=1)
    quality = p.Quality(
        perChannel=p.Channels[float].model_validate(
            dict(zip(DISPLAY_CHANNELS, variation.tolist(), strict=True))
        ),
        overall=float(np.mean(variation)),
    )
    centered = (samples - samples.mean(axis=1, keepdims=True)) * 1e6
    transformed = np.fft.rfft(centered * TAPER, axis=1)
    # Integrated one-sided periodogram. The selected bins exclude DC and Nyquist.
    power = 2 * np.abs(transformed) ** 2 / (WINDOW * np.sum(TAPER**2))
    bands = {
        name: {
            band: float(row[(FREQUENCIES >= low) & (FREQUENCIES < high)].sum())
            for band, (low, high) in BANDS.items()
        }
        for name, row in zip(DISPLAY_CHANNELS, power, strict=True)
    }
    return quality, p.Channels[p.Bands].model_validate(bands)


def alpha_history(summaries: list[Summary], end: int) -> p.AlphaHistory:
    # Channel values are derived solely from the existing aggregate band powers.
    def ratio(row: p.Bands) -> float:
        total = row.delta + row.theta + row.alpha + row.beta + row.gamma
        return row.alpha / total if total > 0 else 0.0

    window = summaries[max(0, end - 29) : end + 1]
    return p.AlphaHistory(
        AF7=[ratio(s.AF7) for _, s in window],
        AF8=[ratio(s.AF8) for _, s in window],
        TP9=[ratio(s.TP9) for _, s in window],
        TP10=[ratio(s.TP10) for _, s in window],
    )


def _summaries() -> list[Summary]:
    samples = load_replay()
    if samples.shape[1] < WINDOW:
        raise ValueError("Public replay is too short. Run make data.")
    # Never join a recording's end and beginning in the same analysis window.
    return [
        summarize(samples[:, start : start + WINDOW])
        for start in range(0, samples.shape[1] - WINDOW + 1, HOP)
    ]


async def _send(ws: WebSocket, kind: str, data: object) -> None:
    event = p.events.validate_python(
        {"type": kind, "mode": "replay", "ts": time_ns() // 1_000_000, "data": data}
    )
    await ws.send_text(event.model_dump_json())


def _measurements(path: Path, allowed: set[str]) -> dict[str, float]:
    """Read one optional report without exposing its metadata or other experiments."""
    try:
        if path.is_symlink():
            raise ValueError("Unexpected metrics path")
        report = json.loads(path.read_text())
        if report["mode"] != "replay":
            raise ValueError("Unexpected metrics mode")
        measured = p.Metrics(mode="replay", measurements=report["measurements"]).measurements
        return {key: measured[key] for key in sorted(allowed) if key in measured}
    except FileNotFoundError:
        return {}
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise HTTPException(503, "Invalid aggregate metrics. Run make eval.") from exc


async def _trial() -> p.Trial:
    """Only the fixed public replay command can run. Only its exit status is consumed."""
    verified = False
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "noha.trial",
            cwd=ROOT,
            env={
                "PYTHONPATH": os.pathsep.join((str(ROOT / "services" / "neuro"), str(ROOT))),
                "PYTHONNOUSERSITE": "1",
                "NUMBA_NUM_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
            },
            stdin=DEVNULL,
            stdout=DEVNULL,
            stderr=DEVNULL,
        )
        try:
            verified = await asyncio.wait_for(process.wait(), timeout=TRIAL_TIMEOUT) == 0
        finally:
            if process.returncode is None:
                with suppress(ProcessLookupError):
                    process.kill()
                await process.wait()
    except (OSError, SubprocessError):
        # Includes timeout and failure to launch. Never relay diagnostics over the wire.
        pass
    return p.Trial(
        status="verified" if verified else "failed",
        simulatedResponse=True,
        localOnly=True,
        finishedAt=time_ns() // 1_000_000,
    )


def create_app() -> FastAPI:
    """Prepare aggregate events before serving to keep the raw recording out of handlers."""
    field = muse_field.enabled()
    muse = os.getenv("NOHA_MUSE") == "1"
    interactive = muse or os.getenv("NOHA_TRIAL") == "1"
    personal = interactive and "NOHA_RECORDINGS" in os.environ
    if muse and personal:
        raise ValueError("Choose either NOHA_MUSE or NOHA_RECORDINGS for this engine.")
    summaries = [] if personal or muse else _summaries()
    enabled = interactive and not personal and not muse
    default_testnet = "0" if muse or personal or os.getenv("NOHA_VAULT_DIR") else "1"
    testnet_enabled = interactive and os.getenv("NOHA_TESTNET", default_testnet) == "1"
    if testnet_enabled and muse and os.getenv("NOHA_MUSE_V5") == "1":
        raise ValueError("Muse v5 uses local signatures only.")
    guarded = os.getenv("NOHA_GUARDED_LOCAL") == "1"
    unified = os.getenv("NOHA_UNIFIED") == "1"
    if (guarded or unified) and (
        not interactive
        or testnet_enabled
        or os.getenv("NOHA_TESTNET") != "0"
        or os.getenv("NOHA_OFFLINE") != "1"
    ):
        raise ValueError("Use the local wallet with offline signing and testnet disabled.")
    pairing = os.environ.pop("NOHA_PAIRING", "") if unified else ""
    headset = None
    if unified:
        if len(pairing) != 64 or not pairing.isascii() or not pairing.isalnum():
            raise ValueError("Start the paired local wallet with make wallet-local.")
        from .live_api import create_app as live_app

        headset = live_app()
    testnet = None
    labels = (
        ["Configured local recordings • AF7/AF8/TP9/TP10 • offline signing only"]
        if personal
        else [
            *LABELS,
            "OpenNeuro ds004148 after enrollment • separate simulated blink trial • no chain activity"
            if interactive
            else "Signal variation only • no authentication or chain activity",
        ]
    )
    if field:
        returns = "Field or Lab 2" if os.getenv("NOHA_MUSE_V7") == "1" else "Wild"
        labels = [f"REPLAYED • UNIVERSE Muse S • Lab1 to {returns} • offline signing only"]
    elif muse:
        destination = "optional Stellar testnet" if testnet_enabled else "offline signing only"
        labels = [f"REPLAYED • HEROIC Muse 2 • full-session recordings • {destination}"]
    elif testnet_enabled:
        labels = [
            "Recorded EEG • optional Stellar testnet"
            + ("" if personal else " • separate simulated blink trial")
        ]
    trial: asyncio.Task[p.Trial] | None = None
    running = p.Trial(status="running", simulatedResponse=True, localOnly=True, finishedAt=None)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        nonlocal trial
        if enabled:
            trial = asyncio.create_task(_trial())
        try:
            async with AsyncExitStack() as stack:
                if headset is not None:
                    await stack.enter_async_context(headset.router.lifespan_context(headset))
                yield
        finally:
            if testnet:
                await testnet.stop()
            if trial is not None:
                trial.cancel()
                with suppress(asyncio.CancelledError):
                    await trial

    app = FastAPI(title="Noha · REPLAYED", version="0", lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["X-Noha-Vault", "Content-Type", "X-Noha-Pairing", "X-Noha-Session"],
    )
    if headset is not None:
        app.mount("/headset", headset)
    vault = None
    if interactive:
        from noha.vault_api import attach

        recordings = None
        if muse:
            from .muse_recordings import MuseRecordings

            recordings = MuseRecordings()
        vault = attach(
            app,
            ROOT / ".cache" / "replay-transactions",
            recordings,
            guarded=guarded,
            headset=headset is not None,
        )
        if vault.muse != muse or vault.field != field:
            raise ValueError("The configured replay source does not match the vault.")
        if recordings is not None:
            summaries = recordings.preview_signal(
                vault.active.owner if vault.active else vault.default_person
            )
            if field or (os.getenv("NOHA_OFFLINE") == "1" and not vault.active):
                recordings.prepare_calibration()
        if testnet_enabled:
            if muse and vault.snapshot().museProfile == "v5":
                raise ValueError("Open the saved Muse v5 vault in offline mode.")
            from noha.testnet import attach_testnet
            from services.attacks.testnet import attach as attach_lab

            attach_lab(app)
            vault.testnet = True
            if os.getenv("NOHA_DEMO") == "1":
                vault.simulated_blink = True
                labels.append("Simulated wake and blink responses · PhysioNet S001R03 cues")

                @app.post("/vault/alertness")
                def alertness(body: p.Alertness) -> p.Alertness:
                    return vault.set_alertness(body)

            testnet = attach_testnet(app, vault, ROOT)

    @app.middleware("http")
    async def local(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.headers.get("origin") not in [None, *ORIGINS]:
            return JSONResponse({"mode": "replay", "detail": "Origin denied"}, status_code=403)
        private = request.url.path.startswith("/vault")
        if (
            pairing
            and request.method != "OPTIONS"
            and (private or request.url.path.startswith("/headset"))
        ):
            supplied = request.headers.get("x-noha-pairing", "")
            if (
                request.headers.get("origin") not in ORIGINS
                or not supplied.isascii()
                or not compare_digest(supplied, pairing)
            ):
                message = "Open the private link from make wallet-local in this tab."
                return JSONResponse(
                    {"detail": message, "error": message},
                    403,
                    headers={"Cache-Control": "no-store"},
                )
        if (
            private
            and request.method != "OPTIONS"
            and not request.url.path.startswith("/vault/receipts/")
        ) and (
            request.headers.get("origin") not in ORIGINS
            or request.headers.get("x-noha-vault") != "1"
        ):
            return JSONResponse(
                {"mode": "replay", "detail": "Use the local Neural Console."},
                status_code=403,
            )
        response = await call_next(request)
        if private:
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            {"mode": "replay", "detail": "Check the recording and request fields."},
            status_code=422,
        )

    @app.exception_handler(HTTPException)
    async def failed(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            {"mode": "replay", "detail": exc.detail}, status_code=exc.status_code
        )

    @app.get("/health")
    async def health() -> p.Health:
        return p.Health(mode="replay", engine=True, chain=testnet_enabled, data=True)

    @app.get("/metrics")
    def metrics() -> p.Metrics:
        """Serve historical aggregates independently of the current replay or trial."""
        data = _measurements(PILOT, PILOT_KEYS) | _measurements(PAIRED, PAIRED_KEYS)
        for name in ("mixed", "phase", "margin", "extended", "weighted"):
            data |= study(SEALED.with_name(f"{name}.json"))
        data |= historical(CROSSDAY, sealed=False) | historical(SEALED, sealed=True)
        data |= external_history(LONGTERM, adjusted=False) | external_history(
            HOLDOUT, adjusted=True
        )
        return p.Metrics(mode="replay", measurements=data)

    @app.websocket("/ws")
    async def feed(ws: WebSocket) -> None:
        if ws.headers.get("origin") not in [None, *ORIGINS]:
            await ws.close(code=1008)
            return
        await ws.accept()
        try:
            controls: tuple[p.Attack, ...] = ()
            channel_labels = labels
            if ws.query_params.get("evidence") == "1":
                try:
                    controls = load_controls()
                except (OSError, ValueError):
                    await ws.close(code=1011, reason="Invalid historical controls")
                    return
                channel_labels = [
                    *labels,
                    "Archived controls • includes historical testnet receipts • positive_ steps are legitimate"
                    if controls
                    else "Archived controls unavailable",
                ]
            await _send(ws, "system.mode", p.System(mode="replay", labels=channel_labels))
            if pairing:
                try:
                    supplied = await asyncio.wait_for(ws.receive_text(), timeout=4)
                except (TimeoutError, KeyError):
                    await ws.close(code=1008)
                    return
                if (
                    ws.headers.get("origin") not in ORIGINS
                    or not supplied.isascii()
                    or not compare_digest(supplied, pairing)
                ):
                    await ws.close(code=1008)
                    return
            for control in controls:
                await _send(ws, "attack.step", control)
            revision = vault.revision if vault else ""
            chart = ws.query_params.get("history") == "1"
            tick = 0
            last_wake = None
            last_hash = None
            while True:
                if testnet and vault and os.getenv("NOHA_DEMO") == "1":
                    if last_wake != vault.alertness:
                        last_wake = vault.alertness
                        await _send(ws, "alertness.state", last_wake)
                    beat = testnet.latest
                    if beat and beat.hash != last_hash:
                        last_hash = beat.hash
                        await _send(ws, "chain.heartbeat", beat)
                if vault and revision != vault.revision:
                    revision = vault.revision
                    tick = 0
                    await _send(ws, "vault.state", p.VaultNotice(revision=revision))
                current = vault.summaries if vault and vault.summaries else summaries
                if current:
                    start = min(len(current) - 1, 29) if chart else 0
                    position = start + tick % (len(current) - start)
                    quality, bands = current[position]
                    await _send(ws, "eeg.quality", quality)
                    await _send(ws, "eeg.bands", bands)
                    if chart:
                        await _send(ws, "eeg.alpha", alpha_history(current, position))
                if trial is not None and tick % 3 == 0:
                    await _send(ws, "auth.trial", trial.result() if trial.done() else running)
                tick += 1
                await asyncio.sleep(HOP / SAMPLE_RATE)
        except WebSocketDisconnect:
            return

    return app
