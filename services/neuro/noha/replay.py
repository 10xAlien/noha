"""Loop public EEG summaries locally, without signing or streaming samples."""

import asyncio
import json
from itertools import cycle
from pathlib import Path
from time import time_ns

import numpy as np
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from numpy.typing import NDArray
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response

from data.eegmmidb import DISPLAY_CHANNELS, SAMPLE_RATE, load_replay
from noha import protocol as p

ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
PILOT = Path(__file__).resolve().parents[3] / "ml" / "metrics" / "baseline.json"
PUBLIC_METRICS = {
    f"baseline_{seconds}s_{stat}"
    for seconds in (4, 12)
    for stat in (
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
}
LABELS = [
    "REPLAYED • PhysioNet EEGMMIDB S001R01 • eyes open",
    "T9/T10 proxies for TP9/TP10",
    "Signal variation only • no authentication or chain activity",
]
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


def create_app() -> FastAPI:
    """Prepare aggregate events before serving to keep the raw recording out of handlers."""
    summaries = _summaries()
    app = FastAPI(title="Noha · REPLAYED", version="0")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    app.add_middleware(CORSMiddleware, allow_origins=ORIGINS)

    @app.middleware("http")
    async def local(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.headers.get("origin") not in [None, *ORIGINS]:
            return JSONResponse({"mode": "replay", "detail": "Origin denied"}, status_code=403)
        return await call_next(request)

    @app.exception_handler(HTTPException)
    async def failed(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            {"mode": "replay", "detail": exc.detail}, status_code=exc.status_code
        )

    @app.get("/health")
    async def health() -> p.Health:
        return p.Health(mode="replay", engine=True, chain=False, data=True)

    @app.get("/metrics")
    def metrics() -> p.Metrics:
        """Serve only aggregate fields from the optional cross-condition pilot."""
        try:
            if PILOT.is_symlink():
                raise ValueError("Unexpected metrics path")
            report = json.loads(PILOT.read_text())
            if report["mode"] != "replay":
                raise ValueError("Unexpected metrics mode")
            measured = p.Metrics(
                mode="replay", measurements=report["measurements"]
            ).measurements
            data = {key: measured[key] for key in sorted(PUBLIC_METRICS) if key in measured}
            return p.Metrics(mode="replay", measurements=data)
        except FileNotFoundError:
            return p.Metrics(mode="replay", measurements={})
        except (KeyError, OSError, TypeError, ValueError) as exc:
            raise HTTPException(503, "Invalid pilot metrics. Run make eval.") from exc

    @app.websocket("/ws")
    async def feed(ws: WebSocket) -> None:
        if ws.headers.get("origin") not in [None, *ORIGINS]:
            await ws.close(code=1008)
            return
        await ws.accept()
        try:
            await _send(ws, "system.mode", p.System(mode="replay", labels=LABELS))
            for quality, bands in cycle(summaries):
                await _send(ws, "eeg.quality", quality)
                await _send(ws, "eeg.bands", bands)
                await asyncio.sleep(HOP / SAMPLE_RATE)
        except WebSocketDisconnect:
            return

    return app
