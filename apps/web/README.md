# Engine monitor

Temporary Next.js protocol viewer. Start the local engine with `make mock` and the viewer with `make web`. Test with `make e2e` when both ports are free. Import `useEngine` from `@/lib/engine` for a mode-aware snapshot, per-event latest values and a bounded summary feed. A reconnect clears stale state. The mock buttons send simulated actions to the loopback service. No wallet keys enter the browser.
