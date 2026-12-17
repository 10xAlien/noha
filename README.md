# Noha · نُهى

Noha unlocks a local signing key with EEG recorded on a different day from enrollment. A Stellar smart account checks the ML-DSA signature, the spending limit and the last authorized heartbeat. Everyday spending stops when that heartbeat is more than 90 seconds old.

## Status

- **Network** · Stellar testnet. The [EEG account](deployments/eeg.json) authorized a [heartbeat `14d3c3da…5736ac`](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) and a [1 XLM payment `0f7d8ca6…195b12`](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12). The expiry test [rejected a late payment `15b982b2…a57910`](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910). [All 34 transactions](docs/TRANSACTIONS.md)
- **Demo mode** · Enroll with public EEG, unlock a month later and sign local XLM instructions. No headset needed. The separate blink trial uses simulated cues. **Live mode** · [Muse S Athena over LSL](docs/LIVE.md) through `make auth-live`. Verified with a synthetic inlet. Wearer testing remains open.
- **Attack Lab** · The quantum break of the fee-payer key is simulated. The other [local checks](apps/mock/README.md#attack-lab) run against the listed fixtures. [Replay evidence](docs/CONTROLS.md) includes historical receipts.
- **Metrics** · On [public EEG](docs/metrics.md), the [replay model](ml/CROSSDAY.md) verified 49–52/75 owner attempts and 1–3/1,125 other-person attempts per run. The separate shape and phase model verified 56/75 and 2/1,125 respectively.
- **Security** · [Unaudited, testnet only](docs/SECURITY.md).

| Contract | Testnet ID |
| --- | --- |
| EEG account | `CBDWRHIU6SJ663Q6AZWZZE4NHRQLSI4JAE2S4C4Q33NTFEIC6FSOZKEY` |
| Expiry test account | `CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3` |
| ML-DSA verifier | `CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y` |
| Presence policy | `CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4` |
| Spending policy | `CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54` |

## How to run

Use macOS or Linux, Make, [Node](.node-version), Corepack and [uv](https://docs.astral.sh/uv/getting-started/installation/). The first run downloads dependencies and public recordings.

```sh
make demo
```

Open the [Neural Console](http://localhost:3000). **REPLAYED** uses real EEG and signs locally. The local wallet starts with 500 simulated XLM.

1. Choose **Enroll with EEG → Enroll vault**. Participant 46 is a selected working example. Two sessions from the first day seal the key.
2. Choose **Unlock vault**. Minute 4 of the return visit opens a 90-second window. Try participant 45 to see a refusal.
3. Choose **Send → Review → Approve with your mind**. Minute 5 signs the exact amount and recipient. Download the receipt to verify the signature.
4. Open **Security** to restore the backup, reissue the credential or add a passkey. After registration, payments over 100 XLM require both EEG and the passkey.

The default vault lasts until the engine stops. The [recordings guide](docs/RECORDINGS.md) covers your own two-day recordings, optional Mac persistence and [signed receipts](docs/REPLAY_TRANSACTIONS.md).

**Judge mode** walks through eleven steps. Use arrow keys, R to restart and Esc to exit. Explore the [site](http://localhost:3000/site) or [browser journal](docs/UI_TESTS.md).

For simulated headset and blink controls, stop replay with Ctrl-C and run `make dev`. In **MOCK**, open the presence pill to try Awake, Drowsy and Asleep.

## Verify the results

![Recorded local verification of the same payment at 40, 90 and 91 seconds](docs/proof.gif)

| Command | Evidence |
| --- | --- |
| `make verify-receipt FILE=receipt.json` | Recompute a downloaded local instruction digest and check ML-DSA and any WebAuthn assertion |
| `make auth` | [Separate enrollment and verification readings](docs/AUTHENTICATION.md), two local signatures and three negative controls |
| `make auth-crossday` | [Reopen and restore a vault](ml/CROSSDAY.md) using month-apart recordings |
| `make eval-phase` | [Shape and phase model](ml/PHASE.md) on all 16 evaluation participants |
| `make proof-paced` | [Local Wasm proof](docs/PROOF.md) with a fresh recording after the heartbeat and a simulated clock at 40, 90 and 91 seconds |
| `make proof-phase` | [Local guarded account](contracts/noha-guarded/README.md) with ML-DSA and a virtual WebAuthn authenticator |
| `make controls` | [Offline controls](docs/CONTROLS.md) and archived decisions |
| `make verify-archive` | 22 signed wallet envelopes, 14 ML-DSA outcomes and the transaction journal |
| `make verify-testnet` | Read-only [testnet receipt checks](docs/onchain.md) while ledger history is available |

The [proof guide](docs/PROOF.md) covers the toolchain, recording cache and [local call journals](docs/LOCAL_TRANSACTIONS.md). The opt-in [testnet workflow](docs/INTENT.md) submits transactions with disposable test funds.

## Development

Install Rust with rustup. Use Stellar CLI 30.0.1 for contract builds. The workspace pins the other tool versions.

```sh
make setup
make check
make test
make build
corepack pnpm exec playwright install chromium
make e2e
make test-replay
make contracts
```

[Architecture](docs/ARCHITECTURE.md) · [Threat model](docs/THREAT_MODEL.md) · [SDK](packages/sdk/README.md) · [UI](apps/web/README.md) · [Design tokens and credits](packages/ui/README.md)

The [data guide](data/README.md) covers Gerwin Schalk’s PhysioNet EEGMMIDB and the two OpenNeuro studies. Noha code uses the [Apache-2.0 license](LICENSE).
