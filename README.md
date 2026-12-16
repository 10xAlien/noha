# Noha

Noha explores local EEG presence and post-quantum authorization for Stellar smart accounts. This repository is an **unaudited, testnet-only prototype**. Never use real funds, production credentials or personal EEG recordings.

## How to run

Use Node from `.node-version`, Corepack and [uv](https://docs.astral.sh/uv/getting-started/installation/). The workspace pins pnpm and Python. On macOS or Linux with Make, run `make demo` for local replay from the public PhysioNet baseline. It uses loopback ports 3000 and 8787. Set `NOHA_OPEN=0` for a headless run. Press Ctrl-C to stop.

For contributors, run `make setup && make check`. Use `make dev` for synthetic events and simulated approval controls. To run the services separately, start `make mock`, then `make web` in a second terminal. See [the protocol](packages/protocol/README.md) for the API boundary.

The current viewer is a development tool. There are no hosted services, on-chain transaction receipts or live authentication claims.

## Signal sources

`make demo` verifies the [PhysioNet EEG Motor Movement/Imagery Dataset](https://physionet.org/content/eegmmidb/1.0.0/) eyes-open baseline for S001 and converts it to a local FIF. This takes a network connection on first use. MNE reads the recording in process. Only signal variation and band power reach the browser. T9 and T10 stand in for TP9 and TP10. Signal variation is a flatline heuristic. It cannot establish identity, electrode fit or liveness.

See [data attribution and license](data/README.md) for Gerwin Schalk's recording and the ODC-By terms. No personal recording is supported. Use `make data` to cache additional public baselines or `make dev` to work without recordings.
