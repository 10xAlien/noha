# Noha · نُهى

Noha unlocks a local signing key with EEG recorded on a different day from enrollment. A Stellar smart account checks the ML-DSA signature, the spending limit and the last authorized heartbeat. Everyday spending stops when that heartbeat is more than 90 seconds old.

## Status

- **Network** · Stellar testnet. The [browser account](deployments/console.json) signed a [heartbeat `b8864e08…1291a2`](https://stellar.expert/explorer/testnet/tx/b8864e08fae43dc5af5733591d035586a3e73d5e6f4973d0be946cd62e1291a2) and returned [1 test XLM `a738906f…ececf4`](https://stellar.expert/explorer/testnet/tx/a738906fff939f8465bda63bbeeacb6e4bf7519bdc837ec8e4fba970d3ececf4). The expiry test [rejected a late payment `15b982b2…a57910`](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910). [All 39 transactions](docs/TRANSACTIONS.md)
- **Demo mode** · Enroll with public EEG, unlock a month later and choose a local instruction or a testnet payment. No headset needed. The separate blink trial uses simulated cues. **Live mode** · [Muse S Athena over LSL](docs/LIVE.md) through `make auth-live`. Verified with a synthetic inlet. Wearer testing remains open.
- **Attack Lab** · The quantum break of the fee-payer key is simulated. The other [local checks](apps/mock/README.md#attack-lab) run against the listed fixtures. [Replay evidence](docs/CONTROLS.md) includes historical receipts.
- **Metrics** · [Weighted EEG](ml/WEIGHTED.md) verified 65–67/75 owner attempts and 0/1,125 other-person attempts per run. [Muse 2 replay](ml/MUSE.md) verified both steps on 12 of 20 later visits with 0 of 440 other-person signatures per run. [All studies](docs/metrics.md) include early refusals and earlier false acceptances.
- **Security** · [Unaudited, testnet only](docs/SECURITY.md).

| Contract | Testnet ID |
| --- | --- |
| Browser account | `CDTJUCF7TBCRWH7QHHCMRYZEDLXQWGGCEH5UBMGKWC6OKZ245UP26NMV` |
| PhysioNet account | `CBDWRHIU6SJ663Q6AZWZZE4NHRQLSI4JAE2S4C4Q33NTFEIC6FSOZKEY` |
| Expiry test account | `CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3` |
| ML-DSA verifier | `CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y` |
| Presence policy | `CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4` |
| Spending policy | `CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54` |

## How to run

Use macOS or Linux, Make, [Node](.node-version), Corepack and [uv](https://docs.astral.sh/uv/getting-started/installation/). The first run downloads dependencies and public recordings.

```sh
make demo
```

Open the [landing page](http://localhost:3000/site) and choose **Get started**, or go directly to the [Neural Console](http://localhost:3000). The **REPLAYED** chip identifies recorded EEG.

1. Choose participant 46 and **Check signal → Continue → Enroll vault**. This selected example uses two recordings from day one. **Test restore** checks that the backup recovers the same signer.
2. **Unlock vault** with minute 4 from the visit about a month later. The unlock lasts 90 seconds. Finish setup with or without a passkey.
3. **Open Stellar testnet → Create and fund** deploys a disposable account and deposits 1 test XLM. Review the payer, amount and minute 5, then choose **Approve with your mind**. The app confirms the heartbeat and payment, locks the vault and offers **Download proof**.
4. For a local payment, use **Wallet → Send**. The balance starts at 500 simulated XLM. Register a passkey under **Security** to require it alongside EEG for local payments above 100 XLM. Try participant 45 on unlock to see a refusal.

Use `NOHA_TESTNET=0 make demo` for local signing alone. Opening the app or enrolling never submits a transaction.

For [Muse 2 replay](ml/MUSE.md), start a separate engine with `NOHA_MUSE=1 make demo`. Choose **Open setup** and keep participant 5, a selected example. Enroll with Visit 2, unlock with Visit 4 A and approve with Visit 4 B. In Security, restore the backup and repeat with Visit 5 A and B. These payments stay local. The model learned from visits 2 and 3 of these 12 people. Eight completed both steps on a later date. Four of the eight with two return dates succeeded on both.

The default vault lasts until the engine stops. The [recordings guide](docs/RECORDINGS.md) covers your own two-day recordings, optional Mac persistence and [signed receipts](docs/REPLAY_TRANSACTIONS.md).

**Judge mode** walks through eleven steps. Use arrow keys, R to restart and Esc to exit. Explore the [site](http://localhost:3000/site) or [browser journal](docs/UI_TESTS.md).

For simulated headset and blink controls, stop replay with Ctrl-C and run `make dev`. In **MOCK**, open the presence pill to try Awake, Drowsy and Asleep.

## Verify the results

![Recorded local verification of the same payment at 40, 90 and 91 seconds](docs/proof.gif)

| Command | Evidence |
| --- | --- |
| `make verify-console FILE=proof.json` | Verify a downloaded [Stellar proof](docs/INTENT.md#browser-approval) offline, including both ML-DSA signatures |
| `make eval-weighted` | Verify the public replay encoder on [month-apart recordings](ml/WEIGHTED.md) |
| `make eval-stability` | Check whether [the same owners pass](docs/metrics.md#did-the-same-owners-pass-every-time) with ten new credentials each |
| `make test-muse`, `make eval-muse`, `make eval-muse-wallet` | Verify [public headband replay](ml/MUSE.md), individual signatures and [wallet instructions](docs/MUSE_TRANSACTIONS.md) |
| `make eval-dortmund`, `make eval-reserved`, `make eval-heroic` | Repeat the [independent lab-cap and headset studies](ml/INDEPENDENT.md) |
| `make verify-receipt FILE=receipt.json` | Recompute a downloaded local instruction digest and check ML-DSA and any WebAuthn assertion |
| `make auth` | [Separate enrollment and verification readings](docs/AUTHENTICATION.md), two local signatures and three negative controls |
| `make auth-crossday` | [Reopen and restore a vault](ml/CROSSDAY.md) using month-apart recordings |
| `make eval-phase` | [Shape and phase model](ml/PHASE.md) on all 16 evaluation participants |
| `make proof-paced` | [Local Wasm proof](docs/PROOF.md) with a fresh recording after the heartbeat and a simulated clock at 40, 90 and 91 seconds |
| `make proof-phase` | [Local guarded account](contracts/noha-guarded/README.md) with ML-DSA and a virtual WebAuthn authenticator |
| `make controls` | [Offline controls](docs/CONTROLS.md) and archived decisions |
| `make verify-archive` | 26 signed wallet envelopes, 16 ML-DSA outcomes and the transaction journal |
| `make verify-testnet` | Read-only [testnet receipt checks](docs/onchain.md) while ledger history is available |

The [proof guide](docs/PROOF.md) covers the toolchain, recording cache and [local call journals](docs/LOCAL_TRANSACTIONS.md). Run `make test-stellar-ui` to repeat the [browser payment](docs/TRANSACTIONS.md#browser-payment-with-cross-day-eeg) using disposable test funds. The [earlier PhysioNet trial](deployments/eeg.json) also signed a [heartbeat](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) and [payment](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12).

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
make test-onboarding
make contracts
```

[Architecture](docs/ARCHITECTURE.md) · [Threat model](docs/THREAT_MODEL.md) · [SDK](packages/sdk/README.md) · [UI](apps/web/README.md) · [Design tokens and credits](packages/ui/README.md)

The [data guide](data/README.md) covers Gerwin Schalk’s PhysioNet EEGMMIDB and the two OpenNeuro studies. Noha code uses the [Apache-2.0 license](LICENSE).
