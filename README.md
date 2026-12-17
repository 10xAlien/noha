# Noha · نُهى

Noha is an experimental Stellar smart account for people who want spending permissions to expire when they step away. A local signer authorizes a heartbeat, and the contract checks how recently it arrived before allowing a payment. The account also enforces a rolling spending limit.

**Testnet only. Unaudited. Never use real funds.** A disposable wallet has accepted a payment authorized using recorded EEG and a simulated blink response. This experiment cannot establish live identity. The matcher accepts some other people's recordings.

![Recorded local replay. Of 16 participants, 15 enrolled, 11 verified a heartbeat and seven authorized a transfer after restore. On separate ledgers the same payment succeeded at 40 and 90 seconds and failed at 91.](docs/proof.gif)

[30-second walkthrough and transcript](docs/PROOF.md#a-fresh-reading-inside-the-window) · [Recorded local results](docs/LOCAL_TRANSACTIONS.md#sequential-replay-and-regression-controls) · [Public testnet transactions](docs/TRANSACTIONS.md)

## How to run

Use macOS or Linux with Make, Node from [.node-version](.node-version), Corepack and [uv](https://docs.astral.sh/uv/getting-started/installation/). The workspace pins pnpm, Python and dependencies. Allow downloads on the first run.

```sh
make demo
```

The [local monitor](http://127.0.0.1:3000) displays public EEG summaries. Watch `auth.trial` for the result of one isolated local signing experiment. Its simulated blink response and cached result are labeled. No payment is sent. Use `NOHA_OPEN=0 make demo` for a headless run. Ctrl-C stops both services. Keep ports 3000 and 8787 free.

| Command | What you can verify |
| --- | --- |
| `make demo` or `pnpm demo` | **REPLAYED** public PhysioNet data. Band power, signal variation and an offline signature trial. Raw recordings stay local. |
| `make dev` | **MOCK** controls. Simulate a blink and payment, then try an impostor or remove the headset. No transaction leaves the browser and local mock service. |
| `make auth` | Enroll on one public recording, verify two separate EEG probes, reject three controls and discard the key. Simulated blink response. |
| `make auth-crossday` | [Month-apart verification](ml/CROSSDAY.md) on public recordings. Enroll twice on day one, reopen the encrypted vault, then restore from backup and verify a second reading. Offline only. |
| `make eval-crossday` | Compare the four-position and lab-cap models, key recovery, false accepts and repeated unlocks. The full study caches about 3.3 GB. |
| `make auth-testnet` | Use the public replay to sign a real Stellar **testnet** heartbeat and pay one free test XLM back to the payer. This creates public ledger entries. |
| `make auth-live` | After explicit consent, use a named local LSL stream to attempt a one-time local proof. No storage or payment. [Hardware requirements](docs/LIVE.md). |
| `make train` and `make eval` | Rebuild the learned projection and compare it against the [baseline](ml/MODEL_CARD.md) on separate participants. |
| `make eval-visits` | Reproduce the [one-month study](ml/VISITS.md) and [exploratory follow-up](ml/PERMANENCE.md). About 880 MB for first use. |
| `make eval-recovery` | Test real signature recovery across participants. Random gate projections can change the [recorded results](ml/RECOVERY.md). |
| `make transactions` | Regenerate the [complete transaction log](docs/TRANSACTIONS.md) offline from the public receipts. |
| `make verify-archive` | Rebuild 22 wallet transaction hashes, check payer signatures and verify 14 ML-DSA outcomes offline. Public inclusion and fees need RPC. |
| `make verify-testnet` | Read back historical testnet transactions and check hashes, outcomes and fees. History can expire. |
| `make smoke-testnet` | Create a fresh disposable wallet with free test XLM. Exercise actual signatures, transfers, invalid authorization, heartbeat expiry and renewal. The vault receives **synthetic embeddings**. No headset is involved. |

Run `make setup` once before individual commands if you skipped the demo. No owner keys are needed. The web page is a temporary integration monitor. The full onboarding and payment interface remains in progress.

## Local account experiments

For these commands, install rustup and run `make setup`. The [local proof guide](docs/PROOF.md) covers the automatic checksum-verified CLI download, the recording cache and browser options. Use `corepack pnpm exec playwright install chromium` or prefix a browser test with `NOHA_BROWSER=chrome`.

| Command | What runs | What is simulated |
| --- | --- | --- |
| `make proof-paced` | A verified heartbeat must precede the next recorded EEG probe, ML-KEM restore and an ML-DSA payment. Fork one local ledger at +40, +90 and +91 seconds. | Acquisition time, ledger timestamps, issuer and balances |
| `make proof-phase` | The [new encoder](ml/PHASE.md), a real [WebAuthn assertion](docs/PASSKEY.md) and ML-DSA jointly authorize a high-value local transfer. Either alone fails. | Public EEG replay and a virtual CTAP2 authenticator with automatic user verification |
| `make proof-tour` | [Three local Wasm paths](docs/PROOF.md) covering presence expiry, bounded agent spending and two-factor authorization with the earlier joint encoder. | Replayed recordings, a virtual passkey and isolated ledgers |
| `make controls` | Recheck local decisions and [archived testnet evidence](docs/CONTROLS.md). | Simulated blink cues and contact events |
| `make eval-phase`, `make eval-paced`, `make eval-consensus` | Reproduce the [full-length](ml/PHASE.md), [short](ml/PACED.md) and [pooled](ml/CONSENSUS.md) studies. | Replay only. No ledger |
| `make eval-longterm`, `make eval-holdout` | Test the original model on [another site](ml/LONGTERM.md), then the site-adjusted model on [13 reserved participants](ml/HOLDOUT.md). | Four visits on laboratory hardware, with incomplete dates |
| `make eval-storage` | Reopen [encrypted files](docs/LOCAL_VAULT.md) at two return visits after caching the external study. | The protected device store is in memory. No Keychain access |

Every local account run produces a Markdown call journal in `.cache/proof/`. [Recorded local cases](docs/LOCAL_TRANSACTIONS.md) have no network effect. [Guarded V2](contracts/noha-guarded/README.md) adds merchant restrictions, escalation, passkeys and delayed guardian recovery. It runs only in the local host.

## On-chain

The [EEG replay](deployments/eeg.json) authorized a [heartbeat](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) and a [one-test-XLM payment](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12) from two disjoint 20-second segments of S001R02. The [local experiment](docs/AUTHENTICATION.md) and [receipt checker](docs/INTENT.md) explain what can be verified. [All test transactions](docs/TRANSACTIONS.md) include funding and deliberate failures.

In a separate run with synthetic embeddings, the [testnet wallet](https://stellar.expert/explorer/testnet/contract/CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3) accepted a [signed payment](https://stellar.expert/explorer/testnet/tx/2c0cc878fb8a33847b231fb90fb9c5db712658d318d47261c9b370c0457e881c), rejected an [invalid signature](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) and rejected a [signed payment after expiry](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910). A [new heartbeat](https://stellar.expert/explorer/testnet/tx/378d346547dddeca1fcf9ba14036118534509dba0c1da358d96f520131882dca) restored [spending](https://stellar.expert/explorer/testnet/tx/8a8f235bd8dd772a403e187c4731302daf08e41a3c438768f4e36418c8c717ee).

| Contract | Testnet ID |
| --- | --- |
| Account used in the expiry test | `CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3` |
| ML-DSA verifier | `CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y` |
| Presence policy | `CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4` |
| Spending policy | `CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54` |

[Receipts and reproduction](docs/onchain.md) · [Shared deployment](deployments/testnet.json) · [Architecture diagram](docs/ARCHITECTURE.md)

## Evaluation and limitations

On [16 held-out participants](ml/MODEL_CARD.md), equal error rate for 20-second verification fell from 31.25% for band power and covariance to 4.17% for a learned linear metric. [EEGNet](ml/deep/README.md) reached 14.58%. At the linear model's calibrated threshold it accepted 6 of 720 wrong-person comparisons and rejected 14 of 48 same-person comparisons. The data came from the same visit. Equipment, contact, muscle and movement artifacts can influence the result. T9 and T10 stand in for TP9 and TP10.

The [one-month evaluation](ml/VISITS.md) used a different lab, electrode configuration and participants. The transferred model's equal error rate rose to 41.67%. An [exploratory model](ml/PERMANENCE.md) improved it to 21.25%. In the [actual recovery test](ml/RECOVERY.md) with the original model, the combination of the matcher and BCH gate accepted 3 of 405 wrong-person comparisons within a visit and 80 of 675 across visits. The exploratory cross-month model recovered **0 of 45 genuine signatures** with the same gate in its [recovery test](ml/metrics/visit_recovery.json). Hardware performance remains unknown.

**Cross-day update.** On the same 20-second eyes-open comparisons the [new four-position encoder](ml/LONGITUDINAL.md) reduced equal error to 12.50%. With two recordings at enrollment and paired eyes-open and eyes-closed readings at the return visit, 15 of 16 people enrolled. After discarding enrollment embeddings, the [joint encoder and sealed vault](ml/CROSSDAY.md) verified 49–52 of 75 genuine readings per run. Ten owners passed the final two readings including an ML-KEM restore. **One to three of 1,125 wrong-person comparisons also verified** in each run. These repeated laboratory recordings come from one return date. The experimental profiles remain separate from live and testnet signing.

**New recovery results.** With [spectral shape and phase](ml/PHASE.md), 15 of 16 people enrolled, 56 of 75 genuine readings verified and eight enrolled people verified on all five readings per run. **Two other-person readings also signed in 1,125 comparisons per run.** This exploratory study reused the earlier evaluation cohort. The [short sequential study](ml/PACED.md) verified both steps for just six of 15 enrolled people. The [separate local account run](docs/PROOF.md) completed seven. The [site-adjusted four-visit test](ml/HOLDOUT.md) verified 16 of 26 genuine attempts and zero of 312 other-person attempts. These results do not establish reliable live authentication.

- On-chain presence means a recent authorized heartbeat. A compromised signing key can refresh it. The clock starts when the ledger executes the call.
- ML-DSA protects the account authorization. The classic fee payer still uses Ed25519. The deployed V1 account has one immutable signer, one supported asset and no passkey or recovery route. Lost keys can strand the balance.
- The local gate's BCH decoder has timing limitations. Reissuing a gate preserves the account's public commitment. Old credentials and backups may remain usable. The opt-in local stream has been tested with synthetic input only. The local storage prototype has no native Keychain test. No personal recording or production keystore is provided.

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

Public replay uses Gerwin Schalk's [PhysioNet EEGMMIDB](https://physionet.org/content/eegmmidb/1.0.0/) under ODC-By. See [data attribution](data/README.md). The repository contains shared linear coefficients, aggregate evaluations and checksums. It excludes recordings, personal templates and neural-network weights. The [longitudinal data](data/README.md) include OpenNeuro ds004148 and [ds007176](ml/LONGTERM.md). The implementation uses MNE, Braindecode, OpenZeppelin Stellar Contracts and the Stellar SDK. [Related projects](docs/research/R3-prior-art.md) include Starseal. [EEG model research](docs/research/R6-eeg-biometrics.md) informed the evaluation.

Noha code is licensed under [Apache-2.0](LICENSE).
