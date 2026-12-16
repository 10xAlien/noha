# Noha · نُهى

Noha is an experimental Stellar smart account for people who want spending permissions to expire when they step away. A local signer authorizes a heartbeat, and the contract checks how recently it arrived before allowing a payment. The account also enforces a rolling spending limit.

**Testnet only. Unaudited. Never use real funds.** The contract works on Stellar testnet. The EEG study is exploratory and does not authorize payments.

## How to run

Use macOS or Linux with Make, Node from [.node-version](.node-version), Corepack and [uv](https://docs.astral.sh/uv/getting-started/installation/). The workspace pins pnpm, Python and dependencies. Allow downloads on the first run.

```sh
make demo
```

The [local monitor](http://127.0.0.1:3000) displays public EEG summaries. Use `NOHA_OPEN=0 make demo` for a headless run. Ctrl-C stops both services. Keep ports 3000 and 8787 free.

| Command | What you can verify |
| --- | --- |
| `make demo` or `pnpm demo` | **REPLAYED** public PhysioNet data. Signal variation and band power only. Raw recordings stay local. |
| `make dev` | **MOCK** controls. Simulate a blink and payment, then try an impostor or remove the headset. No transaction leaves the browser and local mock service. |
| `make eval` | Recreate [the baseline measurements](ml/metrics/baseline.json) from checksum-verified public recordings. |
| `make verify-testnet` | Read back historical testnet transactions and check hashes, outcomes and fees. History can expire. |
| `make smoke-testnet` | Create a fresh disposable wallet with free test XLM. Exercise actual signatures, transfers, invalid authorization, heartbeat expiry and renewal. The vault receives **synthetic embeddings**. No headset is involved. |

Run `make setup` once before individual commands if you skipped the demo. No owner keys are needed. The web page is a temporary integration monitor. The full onboarding and payment interface remains in progress.

## On-chain

The [testnet wallet](https://stellar.expert/explorer/testnet/contract/CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3) accepted a [signed payment](https://stellar.expert/explorer/testnet/tx/2c0cc878fb8a33847b231fb90fb9c5db712658d318d47261c9b370c0457e881c), rejected an [invalid signature](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) and rejected a [signed payment after expiry](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910). A [new heartbeat](https://stellar.expert/explorer/testnet/tx/378d346547dddeca1fcf9ba14036118534509dba0c1da358d96f520131882dca) restored [spending](https://stellar.expert/explorer/testnet/tx/8a8f235bd8dd772a403e187c4731302daf08e41a3c438768f4e36418c8c717ee).

| Contract | Testnet ID |
| --- | --- |
| Account used in the expiry test | `CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3` |
| ML-DSA verifier | `CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y` |
| Presence policy | `CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4` |
| Spending policy | `CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54` |

[Receipts and reproduction](docs/onchain.md) · [Shared deployment](deployments/testnet.json) · [Architecture diagram](docs/ARCHITECTURE.md)

## Evaluation and limitations

In [the public pilot](ml/MODEL_CARD.md), four-second probes produced a 17.56% false accept rate and a 50% false reject rate on six held-out subjects. Enrollment used eyes-open recordings and testing used eyes-closed recordings. These cap recordings do not establish performance across days or on a consumer headset. T9 and T10 stand in for TP9 and TP10. The replay's variation metric detects flat signals. It cannot establish contact, identity or liveness.

- On-chain presence means a recent authorized heartbeat. A compromised signing key can refresh it. The clock starts when the ledger executes the call.
- ML-DSA protects the account authorization. The classic fee payer still uses Ed25519. This version has one immutable signer, one supported asset and no passkey or recovery route. Lost keys can strand the balance.
- The local gate's BCH decoder has timing limitations. Reissuing a gate preserves the account's public commitment. Old credentials and backups may remain usable. No personal recording, hardware authentication or production keystore is provided.

See [security](docs/SECURITY.md), [threat model](docs/THREAT_MODEL.md) and [progress](docs/PROGRESS.md).

## Development

Install rustup for contract tests. The pinned toolchain includes the Wasm target. Use Stellar CLI 30.0.1 or newer for Wasm builds and deployment. Set `STELLAR` to the absolute executable path if needed.

```sh
make setup && make check
make test
make build
corepack pnpm exec playwright install chromium
make e2e
make test-replay
make contracts
```

`make deploy-testnet` checks shared instances and uploads missing code with a disposable fee payer. It writes public deployment metadata. See [the SDK](packages/sdk/README.md) and [account rules](contracts/noha-account/README.md). For UI development run `make mock` and `corepack pnpm --filter web dev` in separate terminals.

## Sources and license

Public replay uses Gerwin Schalk's [PhysioNet EEGMMIDB](https://physionet.org/content/eegmmidb/1.0.0/) under ODC-By. See [data attribution](data/README.md). No recordings or model weights are distributed. The implementation uses MNE, OpenZeppelin Stellar Contracts and the Stellar SDK. [Related projects](docs/research/R3-prior-art.md) include Starseal. [Braindecode candidates](docs/research/R6-eeg-biometrics.md) are research directions.

Noha code is licensed under [Apache-2.0](LICENSE).
