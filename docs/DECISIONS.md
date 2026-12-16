# Decisions

## 2026-12-16 · Foundation

- Adopt the brief's default Apache-2.0 license. Preserve the original planning files locally and use copies in `docs/agents` as the contributor references. No live link or receipts until verified.
- Use Corepack directly to select the workspace version of pnpm. This leaves existing global tool shims intact. Node 24 satisfies Smart Account Kit's higher minimum. Resolve the Python stack through uv and commit both lockfiles.
- Keep one Python schema source in the engine. A FastAPI mock imports the same validators so simulated events are checked before delivery. Generate declarations and reject drift in CI.
- Use a temporary platform monitor until the UI agent supplies the production interface. Keep the mode persistent. Prefer a hosted synthetic mock when authorized for deployment to avoid sending personal signals to a server.
- Preserve privacy over the proposed live waveform feed. Only mock mode can send synthetic frames. Playback may send summary power and flatline indicators. The WebSocket never exposes personal recordings or an authentication score oracle.
