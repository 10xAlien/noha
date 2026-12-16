# Noha

Noha explores local EEG presence and post-quantum authorization for Stellar smart accounts. This repository is an **unaudited, testnet-only prototype**. Never use real funds, production credentials or personal EEG recordings.

## How to run

Use Node from `.node-version`, Corepack and [uv](https://docs.astral.sh/uv/getting-started/installation/). The workspace pins pnpm and Python. On macOS or Linux with Make, run `make demo` for the local engine monitor. It uses loopback ports 3000 and 8787. Set `NOHA_OPEN=0` for a headless run. Press Ctrl-C to stop.

For contributors, run `make setup && make check`. Use `make dev` for synthetic events and simulated approval controls. To run the services separately, start `make mock`, then `make web` in a second terminal. See [the protocol](packages/protocol/README.md) for the API boundary.

The current viewer is a development tool. There are no hosted services, on-chain transaction receipts or live authentication claims.
