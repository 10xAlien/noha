# Noha · نُهى

Noha unlocks a local signing key with EEG recorded on a different day from enrollment. A Stellar smart account checks the ML-DSA signature, the spending limit and the last authorized heartbeat. Everyday spending stops when that heartbeat is more than 90 seconds old.

## Status

- **Network** · Stellar testnet. The Muse browser signed payments of [0.25 test XLM with v3](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc) and [0.10 with v4](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f). The expiry test [rejected a late payment](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910). Guarded [revoked its agent](https://stellar.expert/explorer/testnet/tx/44018abb14325b7cf41e9b390db5ba9d7d761a2a351fbde20b6a997014696c5d) with software credentials. [All 58 transactions](docs/TRANSACTIONS.md)
- **Demo mode** · Replay public EEG to enroll on one day, unlock on a later date and sign locally. No headset needed. The separate blink trial uses simulated cues. **Live mode** · [Muse S Athena over LSL](docs/LIVE.md) through `make live-local` with live dependencies installed. Synthetic inlet checks passed. A physical Athena session remains unverified.
- **Attack Lab** · The quantum break of the fee-payer key is simulated. The [paired wallet](docs/UNIFIED_WALLET.md) checks a signed payment against four refusal cases in a local Stellar contract. The other [local checks](apps/mock/README.md#attack-lab) run against the listed fixtures. [Replay evidence](docs/CONTROLS.md) includes historical receipts.
- **Metrics** · [Muse S v7](ml/MUSE_V7.md) verified both readings for 8/22 field and 7/22 lab wearers. The model matched 0/722 usable wrong-person field readings and 0/840 lab readings. Three of 21 completed both dates. The [weighted cap model](ml/WEIGHTED.md) verified 65–67/75 owner and 0/1,125 other-person readings per run. [Development results and transfer tests](docs/metrics.md)
- **Security** · [Unaudited, testnet only](docs/SECURITY.md).

| Contract | Testnet ID |
| --- | --- |
| [Muse v4 browser](deployments/muse-v4-console.json) | `CDQ3PMX7JEWTJPTDILUOMX3PQW47FN4XPQYMRJMUDS7WN3SZ4QEGUHRB` |
| [Muse v3 browser](deployments/muse-console.json) | `CC32IWT6FTE6VGYNGDDC4A25CCNRSCXDV27NWGJYJTAHRTYUZGNLIHHO` |
| Guarded V2 | `CAFELZRAXMKS4PEJ46XBTH3B5XE42YBKNOD4JBHWWKVT6YOUIB2H7IUI` |
| Browser account | `CDTJUCF7TBCRWH7QHHCMRYZEDLXQWGGCEH5UBMGKWC6OKZ245UP26NMV` |
| PhysioNet account | `CBDWRHIU6SJ663Q6AZWZZE4NHRQLSI4JAE2S4C4Q33NTFEIC6FSOZKEY` |
| Expiry test account | `CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3` |
| ML-DSA verifier | `CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y` |
| Presence policy | `CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4` |
| Spending policy | `CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54` |

## Local Muse authentication

Run **`make wallet-local`** with [dependencies and UNIVERSE recordings](docs/UNIFIED_WALLET.md) cached. The launcher opens a private Authentication tab on localhost. The paired wallet uses an isolated Stellar ledger and simulated XLM.

1. Choose participant **117**. Check the signal and enroll from **Lab 1**.
2. Unlock with **Field A**, review a payment and approve with **Field B**.
3. In **Security**, restore the backup. Unlock with **Lab 2 A** and sign again with **Lab 2 B**. Both dates use the same signer.
4. In **Attack Lab**, select **Run contract checks**. [Local transaction journal](docs/UNIFIED_TRANSACTIONS.md)

Use `make muse-v7-local` for standalone replay or `make muse-v6-local` for the [earlier roster model](ml/MUSE_V6.md).

For a physical headband, run `make live-check` with the live dependencies installed, then `make live-local`. The [headset console](docs/LIVE.md) checks electrode contact and requires fresh EEG. It uses a separate live model.

### Muse 2 replay

With dependencies installed and the [HEROIC archive](data/HEROIC.md) cached, run `make muse-v5-local`. This opens [Authentication](http://localhost:3000/?view=authentication) with Stellar disabled. The same flow is available from the landing page, the console and the **Auth** tab on a phone.

Choose participant **2**, **5**, **11** or **12**. Enroll with **Visit 2**, unlock with **Visit 4 · A**, then choose **Sign a local payment** and approve with **Visit 4 · B**. To try the next date, restore the backup in Security and repeat with **Visit 5 · A** and **B**. The flow keeps the original signer and requires fresh EEG after restore. [Local receipts](docs/MUSE_V5_TRANSACTIONS.md) cover both return dates.

## How to run

Use macOS or Linux, Make, [Node](.node-version), Corepack and [uv](https://docs.astral.sh/uv/getting-started/installation/). The first run downloads dependencies and public recordings.

```sh
make demo
```

Open the [landing page](http://localhost:3000/site) and choose **Get started**, or go directly to the [Neural Console](http://localhost:3000). The **REPLAYED** chip identifies recorded EEG.

1. Choose participant 46 and **Check signal → Continue → Enroll vault**. This selected example uses two recordings from day one. **Test restore** checks that the backup recovers the same signer.
2. **Unlock vault** with minute 4 from the visit about a month later. The unlock lasts 90 seconds. Finish setup with or without a passkey.
3. **Open Stellar testnet → Create and fund** deploys a disposable account and deposits 0.01–1.00 test XLM. The preset returns 1 test XLM to the disposable payer. You can select an existing Stellar testnet G address. Review the recipient, amount and minute 5, then choose **Approve with your mind**. The app confirms the heartbeat and payment, locks the vault and offers **Download proof**.
4. For a local payment, use **Wallet → Send**. The balance starts at 500 simulated XLM. Register a passkey under **Security** to require it alongside EEG for local payments above 100 XLM. Try participant 45 on unlock to see a refusal.

Use `NOHA_TESTNET=0 make demo` for local signing alone. Opening the app or enrolling never submits a transaction.

For [Muse 2 replay](ml/MUSE.md), start a separate engine with `NOHA_MUSE=1 make demo`. Choose **Open setup** and keep participant 5, a selected example. Enroll with Visit 2, unlock with Visit 4 A and approve with Visit 4 B. In Security, restore the backup and repeat with Visit 5 A and B. This command signs locally. Enable the separate Stellar review with `NOHA_MUSE=1 NOHA_TESTNET=1 make demo`. The model learned from visits 2 and 3 of these 12 people. Eight completed both steps on a later date. Three of the eight with two return dates succeeded on both.

For a local comparison, `make muse-v5-local` selects [v5](ml/MUSE_V5.md) and `make muse-local` selects [v4.2](ml/MUSE_V4_2.md). Each restored credential selects its own original profile. The v5 launcher accepts only local instructions.

The default vault lasts until the engine stops. The [recordings guide](docs/RECORDINGS.md) covers your own two-day recordings, optional Mac persistence and [signed receipts](docs/REPLAY_TRANSACTIONS.md).

Under **Security**, export an [encrypted backup](docs/PORTABLE.md) and store the recovery code separately. Under **Agent guardrails**, deny the initial request, simulate another purchase or revoke the local agent.

**Judge mode** walks through eleven steps. Use arrow keys, R to restart and Esc to exit. Explore the [site](http://localhost:3000/site) or [browser journal](docs/UI_TESTS.md).

For simulated headset and blink controls, stop replay with Ctrl-C and run `make dev`. In **MOCK**, open the presence pill to try Awake, Drowsy and Asleep.

## Verify the results

![Recorded local verification of the same payment at 40, 90 and 91 seconds](docs/proof.gif)

| Command | Evidence |
| --- | --- |
| `make verify-console FILE=proof.json` | Verify a downloaded [Stellar proof](docs/INTENT.md#browser-approval) offline, including both ML-DSA signatures |
| `make eval-curves` | Rebuild the [ROC, DET and rolling-window results](docs/SCORE_CURVES.md) in Transparency |
| `make eval-weighted` | Verify the public replay encoder on [month-apart recordings](ml/WEIGHTED.md) |
| `make eval-stability` | Check whether [the same owners pass](docs/metrics.md#did-the-same-owners-pass-every-time) with ten new credentials each |
| `make eval-muse-v3-1`, `make eval-muse-v4`, `make eval-muse-v4-1`, `make eval-muse-v4-2` | Repeat five credential sets and the full and shortened signal checks |
| `make eval-muse-v7`, `make eval-muse-v7-repeat` | Verify one-wearer enrollment, external probes and the same signer on two later dates |
| `make test-wallet-local` | Check paired Authentication, two visits, local Guarded payments, freeze and recovery |
| `make build && make test-wallet-passkey` | Check a virtual passkey and EEG over the cumulative 100 XLM threshold in Chrome |
| `make guarded-lifecycle` | Exercise the compiled account with disposable local recovery, revocation and freeze fixtures |
| `make eval-awake-local` | Measure [rolling wake checks](ml/AWAKE.md) on cached recordings |
| `make eval-muse-v6` | Verify the Muse S lab and field rosters with five fresh credential sets |
| `make test-muse-v6` | Test local enrollment, refusal, unlock and signing in Chrome or Playwright Chromium |
| `make eval-muse-v5` | Verify the cohort replay, independent lab and field transfer, and every contiguous control window |
| `NOHA_MUSE_V5=1 NOHA_TEST_WEARER=12 make test-muse` | Exercise v5 through both dates, backup recovery and local receipt verification |
| `make eval-muse-universe` | Verify the [Muse S cross-day recordings](ml/WEARABLE_DATES.md#universe-muse-s) using the local cache |
| `make eval-muse-independent` | Measure [one-date enrollment on three independent datasets](ml/MUSE_INDEPENDENT.md) from cached recordings |
| `NOHA_MUSE_V4=1 make test-muse` | Verify enrollment, refusal, both return dates, local receipts and recovery in the browser |
| `make test-muse`, `make eval-muse`, `make eval-muse-wallet` | Verify [public headband replay](ml/MUSE.md), individual signatures and [wallet instructions](docs/MUSE_TRANSACTIONS.md) |
| `make eval-dortmund`, `make eval-reserved`, `make eval-heroic` | Repeat the [independent lab-cap and headset studies](ml/INDEPENDENT.md) |
| `make verify-receipt FILE=receipt.json` | Recompute a downloaded local instruction digest and check ML-DSA and any WebAuthn assertion |
| `make auth` | [Separate enrollment and verification readings](docs/AUTHENTICATION.md), two local signatures and three negative controls |
| `make auth-crossday` | [Reopen and restore a vault](ml/CROSSDAY.md) using month-apart recordings |
| `make eval-phase` | [Shape and phase model](ml/PHASE.md) on all 16 evaluation participants |
| `make proof-paced` | [Local Wasm proof](docs/PROOF.md) with a fresh recording after the heartbeat and a simulated clock at 40, 90 and 91 seconds |
| `make proof-phase` | [Local guarded account](contracts/noha-guarded/README.md) with ML-DSA and a virtual WebAuthn authenticator |
| `make controls` | [Offline controls](docs/CONTROLS.md) and archived decisions |
| `make verify-archive` | Recorded wallet and Guarded envelopes, authorization factors and the transaction journal |
| `make verify-testnet` | Read-only [testnet receipt checks](docs/onchain.md) while ledger history is available |

The [proof guide](docs/PROOF.md) covers the toolchain, recording cache and [local call journals](docs/LOCAL_TRANSACTIONS.md). Run `make test-muse-onboarding` to stop at review, `NOHA_TESTNET_AMOUNT=0.25 make test-muse-stellar` to repeat the [Muse transfer](deployments/muse-console.json), or `make test-stellar-ui` to repeat the [browser payment](docs/TRANSACTIONS.md#browser-payment-with-cross-day-eeg) using disposable test funds. The [browser trial](deployments/console.json) recorded its [heartbeat](https://stellar.expert/explorer/testnet/tx/b8864e08fae43dc5af5733591d035586a3e73d5e6f4973d0be946cd62e1291a2) and [payment](https://stellar.expert/explorer/testnet/tx/a738906fff939f8465bda63bbeeacb6e4bf7519bdc837ec8e4fba970d3ececf4). The [earlier PhysioNet trial](deployments/eeg.json) also signed a [heartbeat](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) and [payment](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12).

Run `make site` for the static landing page and isolated browser demo. The export includes the **MOCK** walkthrough and public receipt links. Local signing and headset monitoring run from the full workspace. See [integration transactions](docs/INTEGRATION_TRANSACTIONS.md) and the [walkthrough](docs/submission.md).

## Development

Install Rust with rustup. `make contracts` verifies a pinned Stellar CLI 30.0.1 archive or uses the supplied `STELLAR` executable. The workspace pins the other tool versions.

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
