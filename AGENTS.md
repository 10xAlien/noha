# Noha

## Run locally

Keep the website and previews on localhost. Do not publish, tunnel or deploy them without explicit owner authorization.

Use [`make wallet-local`](docs/UNIFIED_WALLET.md) with UNIVERSE and the offline contract dependencies cached for paired Muse v7 Authentication, two return visits and Guarded payments. Use `make test-wallet-local` for the browser check. This launcher disables network submissions and opens a private pairing link. Keep the link local.

Use `make muse-local` after setup with the HEROIC archive cached for offline one-date enrollment, unlock and signing. It opens [Authentication](http://localhost:3000/?view=authentication) with Stellar disabled.

Use Node from [.node-version](.node-version), Corepack and uv. Run `make setup` to install dependencies and the commit hook. Use `make demo` for cross-day EEG enrollment and local signing, `make auth` for the separate PhysioNet trial, `make eval-weighted` to measure month-apart signatures and `make dev` for interactive mock controls. Open the [Neural Console](http://localhost:3000) or [site](http://127.0.0.1:3000/site). Only the separate Stellar testnet screens in replay submit payments after review. Use `NOHA_TESTNET=0 make demo` for local signing alone. `make test-onboarding` stops before submission. `make test-stellar-ui` submits five public testnet transactions and records the run in `deployments/transactions.local.md`.

Use `NOHA_MUSE=1 make demo` for [public headband replay](ml/MUSE.md), `make test-muse` for its browser flow and `make eval-muse` for cross-day signatures. These commands submit no ledger transactions. Use `NOHA_MUSE_V4=1` for single-date model calibration. `make test-muse-onboarding` stops at review. `make test-muse-stellar` sends five testnet transactions and `make guarded-testnet` sends nine with disposable software factors. Both commands journal receipts.

Use `make live` for the consent-based headset console. `make site` exports the landing pages and a browser-only mock.

## Contribute

Read the [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md) and [design handoff](docs/design/HANDOFF.md). Use the shared tokens and protocol. Run `make protocol` after schema changes and `make check` before commits. Use one imperative line in `type(scope): summary` form, at most 72 characters. Keep recordings, secrets and build output local. See the [README](README.md) for browser checks and contract builds.
