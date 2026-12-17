# Noha web

Run `make dev` in the repository root for the [Neural Console](http://127.0.0.1:3000), [setup](http://127.0.0.1:3000/?view=onboarding) and [site](http://127.0.0.1:3000/site). Use `make demo` for the [replay wallet](http://localhost:3000). Both services run on loopback. [Cross-day signing](../../docs/RECORDINGS.md) uses two visits and a locally verified ML-DSA signature. Personal acquisition uses the [local LSL command](../../docs/LIVE.md).

The [design handoff](../../docs/design/HANDOFF.md) supplies layouts, [tokens and artwork](../../packages/ui/README.md). The app loads three open font families locally. The marketing story uses an interactive, captioned animation. The waveform examples on the site are illustrations.

- [Engine state](src/lib/engine.ts) resets on disconnect and mode changes. The four-second display buffer accepts synthetic samples only.
- [Evidence](src/lib/evidence.ts) validates the control archive and metric keys before rendering. The [transaction journal](../../docs/TRANSACTIONS.md) and [measurements](../../docs/metrics.md) are also available from Transparency.
- [Vault actions](src/lib/vault.ts) send named readings and reviewed local amounts. The engine signs fixed instructions. Every accepted signature has a downloadable JSON receipt. Optional WebAuthn approval uses localhost.
- [Mock requests](../mock/README.md) handle presence, enrollment, daily limits and transfers. Account setup and restore use a public practice code and metadata-only JSON. A real vault stays in the engine.

Run `make e2e` and `make test-replay` with ports 3000 and 8787 free. See the [interaction checks](../../docs/UI_TESTS.md).
