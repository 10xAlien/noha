# Noha web

Run `make demo` for [Docker replay with Muse 2](../../docs/datasets.md). The steps below use the native OpenNeuro cap recordings.

Run `make demo-native` from the repository root to open the [Neural Console](http://localhost:3000) in **REPLAYED** mode. The web app and EEG engine listen on loopback ports 3000 and 8787. Use `NOHA_INSTANCE=1 make demo-native` for [port 3001](http://localhost:3001) and engine port 8788. Use `localhost` for passkey registration.

## From the site to a signature

1. Open the [home page](http://localhost:3000/site). **Play video** opens the locally hosted [two-minute film](public/story/noha.webm). Pause to jump among five chapters. Press **K** for playback, **C** for captions or **F** for full screen.
2. Choose **Get started** on the page or at the end of the film. [Guided setup](http://localhost:3000/?view=onboarding) checks day-one signal quality, enrolls a signer, lets you test backup recovery and unlocks with a later recording. Try participant 46 and minute 4, then add a passkey or continue.
3. Choose **Sign a local payment** for a simulated XLM transfer. Use minute 5 to sign the reviewed instruction. The [recordings guide](../../docs/RECORDINGS.md) covers local receipt verification, persistent vaults and private EEG imports.
4. For a separate [Stellar testnet run](../../docs/RECORDINGS.md#sign-on-stellar-testnet), choose **Open Stellar testnet** and unlock again if prompted. **Create and fund** deploys a smart account and funds it with the reviewed amount of 0.01–1.00 test XLM. A second review authorizes the heartbeat and return payment. Network activity links to the ledger and **Download proof** saves signed envelopes.

Public replay enables testnet review by default. With `NOHA_MUSE=1`, `NOHA_RECORDINGS` or `NOHA_VAULT_DIR`, add `NOHA_TESTNET=1` to opt in. `NOHA_TESTNET=0 make demo-native` disables the testnet UI and routes.

## Which recordings the vault uses

New OpenNeuro vaults use [Weighted](../../services/neuro/noha/weighted.py). The two first-day sessions each pair 120 seconds of eyes-open rest with 120 seconds of eyes-closed rest. Enrollment uses eight minutes in all, about 60 MB on first download. Each session needs at least 20 of 30 clean intervals. Each return reading pairs 60 seconds per condition, about 15 MB on first download.

New private v1 vaults use the [Margin model](../../ml/MARGIN.md) with the conservative 1.35 cutoff for FCz-referenced recordings. Each first-day reading uses 60 seconds per condition and needs 10 of 15 clean intervals. Use `--enroll-second` for [extended private enrollment](../../docs/RECORDINGS.md#use-two-of-your-own-visits). This requires 20 of 30 clean intervals in each session and keeps the same one-minute-per-condition return check. The [independent studies](../../ml/INDEPENDENT.md) report separate results for the Dortmund lab cap and HEROIC Muse 2.

For **MOCK** controls, run `make dev` and open the [practice console](http://127.0.0.1:3000). [Live acquisition](../../docs/LIVE.md) uses the local LSL command.

## Implementation

The [design handoff](../../docs/design/HANDOFF.md) supplies layouts, [tokens and artwork](../../packages/ui/README.md). The app loads its open font families locally. The waveform examples on the site are illustrations.

- The [browser wallet's interface](src/noha) also draws the landing hero. Its [shell](src/noha/Shell.tsx) sits above the routes, so the brain on the landing page becomes the one in the wallet. `make dev` and `make build` leave the wallet out. Run `corepack pnpm build:wallet` for the static wallet in `dist/wallet`.
- [Engine state](src/lib/engine.ts) resets on disconnect and mode changes. The four-second display buffer accepts synthetic samples only.
- [Evidence](src/lib/evidence.ts) validates the control archive and metric keys before rendering. The [transaction journal](../../docs/TRANSACTIONS.md) and [measurements](../../docs/metrics.md) are also available from Transparency.
- [Vault actions](src/lib/vault.ts) send named readings and reviewed instructions to the local engine. The [testnet screen](src/components/Stellar.tsx) tracks network confirmations separately from the simulated wallet.
- [Mock requests](../mock/README.md) handle presence, enrollment, daily limits and transfers. Account setup and restore use a public practice code and metadata-only JSON. A real vault stays in the engine.

## Browser checks

Stop the demo first. Each [Playwright run](../../playwright.config.ts) starts its own services. Use the default public replay settings for onboarding and testnet checks.

| Command | Coverage | Stellar submissions |
| --- | --- | --- |
| `make e2e` | Site, film, mock setup, console and wallet | None |
| `make test-failures` | Built browser wallet from the landing page to every action, screen size and outage | None, an in-memory testnet answers |
| `make test-replay` | EEG recovery, wrong participant, receipts and passkey | None |
| `make test-onboarding` | Home page through enrollment, restore and testnet review | None |
| `make test-muse` | Public headband replay, local signatures and recovery | None |
| `make test-muse-onboarding` | Visit 2 enrollment through Visit 4 testnet review | None |
| `make test-stellar-ui`, `make test-muse-stellar` | Full public testnet flow through payment confirmation | Yes, logged in `deployments/transactions.local.md` |

Set `NOHA_SCREENSHOTS=1` with `make test-onboarding` or `make test-stellar-ui` to save frames under `.cache/stellar-ui/`. See the [interaction checks](../../docs/UI_TESTS.md).

## Additional modes

Use `NOHA_MUSE=1 NOHA_TESTNET=1 make demo-native` for the separate Muse testnet review or `make live` for the consent-based local headset session. Replay Security supports [encrypted export, import and deletion](../../docs/PORTABLE.md).

Run `make site` to create an isolated static export. The build prints its output directory. Serve that directory at the origin root. The homepage and six site pages link to `/demo/`, a browser walkthrough with public signal summaries, simulated approvals, guardrails and recorded testnet receipts. No local service is required. The export excludes the local app, private storage and headset routes.
