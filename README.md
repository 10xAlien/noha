<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img src="docs/assets/logo-light.svg" width="92" height="92" alt="Noha wave">
  </picture>
</p>
<h1 align="center">Noha</h1>
<p align="center"><strong>Your mind is the key.</strong></p>
<p align="center">An EEG match unlocks a local ML-DSA signer. A Stellar smart account limits spending and checks when the signer was last present.</p>
<p align="center">
  <a href=".github/workflows/check.yml"><img alt="CI build and test" src="docs/assets/ci.svg"></a>
  <a href="LICENSE"><img alt="Apache-2.0" src="docs/assets/licence.svg"></a>
  <a href="deployments/testnet.json"><img alt="Stellar testnet" src="docs/assets/testnet.svg"></a>
</p>

## 30-second judge path

> [!TIP]
> From the repository root, run `make demo` or `docker compose up`. Open [localhost:3000](http://localhost:3000) when the URL appears and select **Judge mode**. The eleven steps take about three minutes.

The first build downloads the pinned dependencies and recording sample. The tour previews the entire flow without moving funds. To see a refusal on Stellar, select **Attack Lab → Forged signature → Run attack** and open the resulting hash.

> [!IMPORTANT]
> Testnet only and unaudited. Don't use real funds.

## What it is

Noha is a local wallet and a set of [Stellar smart contracts](contracts/README.md). An earlier EEG reading seals a randomly generated signing key. A matching return reading unlocks the signer. A separate reading authorizes a reviewed payment.

> [!NOTE]
> The demo replays public EEG recordings, so no headset is needed. Live mode uses a Muse S Athena.

## Why it matters

A background agent can keep asking a wallet to spend after its owner leaves. Noha gives the account an independent deadline. After 90 seconds without an authorized heartbeat, the account rejects a transfer even with a valid owner signature. Compare the [accepted payment and expired attempt](deployments/expiry.json), or repeat the boundary check with `make proof-control`.

## How it works

```mermaid
flowchart LR
  A["Public replay or local headset"] --> B["Quality, identity and wake checks"]
  B --> C["Blink challenge and local vault"]
  C --> D["ML-DSA-44 signer"]
  D --> E["Heartbeat"]
  D --> F["Reviewed transfer"]
  E --> G["Stellar presence policy"]
  F --> H["Noha smart account"]
  G --> H
  H --> I["CAP-87 verifier and spending policy"]
  I --> J["Testnet transaction receipt"]
```

The [Docker flow](scripts/container_demo.py) feeds recorded samples directly into the engine. A funded, unlocked account renews its heartbeat every 30 seconds while the match and awake state remain valid. Drowsy and asleep states lock the vault and stop renewal. The [account](contracts/noha-account/README.md) measures the 90-second window using ledger time. The [host headset flow](docs/LIVE.md) ends at a locally verified signature.

## Features

- **Enrollment and recovery** with a sealed credential, encrypted backup and credential reissue in [Security](docs/AUTHENTICATION.md).
- **Presence and spending limits** enforced by the [Stellar contracts](contracts/README.md), including a standalone recipient allowlist and a deterministic account factory.
- **Agent approvals** with a local budget and revocation exercise in `make agent-sim`. [Guarded V2](contracts/noha-guarded/README.md) separately verifies agent limits, passkeys, freeze and recovery in Wasm.
- **Transparency** with [measured results](docs/metrics.md), [Attack Lab controls](docs/CONTROLS.md) and independently verifiable transaction envelopes.

## Quick start

Install Docker with Compose. No account, API key, Rust installation or environment file is required. Run one of the following commands from the checkout.

```sh
make demo
```

Without Make, use `docker compose up`. Both launch the [same service](compose.yaml). Leave it running and open the printed URL. Press Ctrl-C to stop.

1. In **REPLAYED**, open **Authentication** and choose **Get started**. Enroll participant **5** with Visit 2, select **Test restore**, then **Continue**. Unlock with Visit 4 A. The encrypted backup stays in memory until the session ends.
2. Open the console and choose **Open Stellar testnet**. Review the account, deposit and destination. Select **Create and fund**.
3. Review the payment back to the test payer. Select **Approve with your mind** for Visit 4 B. Open the heartbeat and payment hashes or download the [signed proof](docs/INTENT.md#browser-approval).

The first run checks the network and release hashes, generates local testnet keys and requests test XLM from Friendbot with retries. Keep `.noha/` private. A testnet reset triggers [redeployment from the committed Wasm](contracts/release/SHA256SUMS) and records the active addresses in `.noha/testnet.json`. Docker caches verified public recordings in a named volume.

Run `make doctor` before startup to check Docker, ports, RPC and Friendbot. To change ports, copy [.env.example](.env.example) to `.env`, change `NOHA_PORT` and `NOHA_ENGINE_PORT`, then run `make demo` again. Both ports bind to loopback. If a download, Friendbot or RPC is unavailable, the app starts in **MOCK** and shows a recovery message. Restart after connectivity returns. To force a local walkthrough, use `NOHA_MOCK=1 docker compose up`.

## Run modes

| Chip | Source | Actions |
| --- | --- | --- |
| **LIVE** | `make live` on the host with a [Muse S Athena and local LSL publisher](docs/LIVE.md) | Consent, contact checks, measured wake state, blink prompts and local signing. Physical headset validation remains open. |
| **REPLAYED** | `make demo` with public HEROIC EEG and PhysioNet clips | Recorded identity match, simulated wake and blink inputs, local signing and optional Stellar testnet actions. |
| **MOCK** | Offline fallback or `make dev` | Synthetic events, simulated balances and local controls. No ledger submissions. |

> [!WARNING]
> Awake and asleep states are signal measurements, not medical judgements.

## Attack Lab

Each **Run attack** in the connected Docker demo uses a disposable testnet wallet. A ledger result of **FAILED** still has a transaction hash. Open it to inspect the result on Stellar Expert. An interrupted submission remains unconfirmed until inclusion is verified.

| Scenario | What the test demonstrates |
| --- | --- |
| Impostor, replayed EEG, synthetic EEG | Local identity, freshness and blink checks with controlled inputs |
| Edited signal, locked device, helper integrity | Local signal quality, session access and sealed-record integrity |
| Forged signature | The verifier rejects an altered ML-DSA signature |
| Signature replay | The second invocation reuses a consumed authorization |
| Stale heartbeat | A correctly signed transfer arrives after the 90-second window |
| Quantum key break **(simulated)** | Even a compromised fee payer lacks the wallet signature |

For the first six checks, the [local fixture](services/attacks/fixtures.py) records the refusal and the [testnet runner](packages/sdk/src/smoke.mts) submits a transfer without an owner signature. The receipt proves the authorization failure. The EEG decision stays local. **MOCK** produces no explorer links for new attempts.

## Verify on-chain

[Payment and ten Attack Lab receipts](docs/DEMO_RECEIPTS.md) · [Release manifest](deployments/testnet.json) · [Wasm checksums](contracts/release/SHA256SUMS) · [Archived ledger journal](docs/TRANSACTIONS.md)

| Contract | Stellar testnet ID |
| --- | --- |
| ML-DSA verifier | [`CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y`](https://stellar.expert/explorer/testnet/contract/CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y) |
| Presence policy | [`CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4`](https://stellar.expert/explorer/testnet/contract/CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4) |
| Spending policy | [`CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54`](https://stellar.expert/explorer/testnet/contract/CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54) |
| Recipient allowlist | [`CBG5GKKUM4AXNLUTVV6FBXJ5LN535YWW5CVWQZUPVDAQZZUTT5YL6HNC`](https://stellar.expert/explorer/testnet/contract/CBG5GKKUM4AXNLUTVV6FBXJ5LN535YWW5CVWQZUPVDAQZZUTT5YL6HNC) |
| Factory | [`CC4NECSLEFMBVTM7H22LNZFMIIIFFZKDJT7K4P5OCJWHRC3MCNRTKUYV`](https://stellar.expert/explorer/testnet/contract/CC4NECSLEFMBVTM7H22LNZFMIIIFFZKDJT7K4P5OCJWHRC3MCNRTKUYV) |
| Reference account | [`CBZOCZRNSA5OXODPGXEEJINEKKGFZUPEMNTTQRSJ3NIFIBFULNEYARNP`](https://stellar.expert/explorer/testnet/contract/CBZOCZRNSA5OXODPGXEEJINEKKGFZUPEMNTTQRSJ3NIFIBFULNEYARNP) |

The factory's reference account is unfunded. Each enrollment uses a new signer and a separate wallet. See the [Muse payment](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc) and the [expired payment](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910). Testnet history expires. Run `make verify-archive` for the signed offline evidence or `make verify-console FILE=proof.json` for a downloaded proof.

<details>
<summary>Archived testnet accounts and sample transactions</summary>

| Trial | Account | Stellar Expert |
| --- | --- | --- |
| [Muse v3](deployments/muse-console.json) | `CC32IWT6FTE6VGYNGDDC4A25CCNRSCXDV27NWGJYJTAHRTYUZGNLIHHO` | [payment](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc) |
| [Muse v4](deployments/muse-v4-console.json) | `CDQ3PMX7JEWTJPTDILUOMX3PQW47FN4XPQYMRJMUDS7WN3SZ4QEGUHRB` | [payment](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f) |
| [Guarded V2](deployments/guarded.json) | `CAFELZRAXMKS4PEJ46XBTH3B5XE42YBKNOD4JBHWWKVT6YOUIB2H7IUI` | [revoke](https://stellar.expert/explorer/testnet/tx/44018abb14325b7cf41e9b390db5ba9d7d761a2a351fbde20b6a997014696c5d) |
| [Cross-day browser](deployments/console.json) | `CDTJUCF7TBCRWH7QHHCMRYZEDLXQWGGCEH5UBMGKWC6OKZ245UP26NMV` | [heartbeat](https://stellar.expert/explorer/testnet/tx/b8864e08fae43dc5af5733591d035586a3e73d5e6f4973d0be946cd62e1291a2) · [payment](https://stellar.expert/explorer/testnet/tx/a738906fff939f8465bda63bbeeacb6e4bf7519bdc837ec8e4fba970d3ececf4) |
| [PhysioNet](deployments/eeg.json) | `CBDWRHIU6SJ663Q6AZWZZE4NHRQLSI4JAE2S4C4Q33NTFEIC6FSOZKEY` | [heartbeat](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) · [payment](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12) |
| [Expiry control](deployments/expiry.json) | `CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3` | [expired](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910) · [invalidSignature](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) |

</details>

## Architecture and repo map

The [architecture](docs/ARCHITECTURE.md) follows one [shared protocol](packages/protocol/README.md) from the engine to the console. [Engineering decisions](docs/DECISIONS.md) record the boundaries between modes and signing paths.

| Path | Responsibility |
| --- | --- |
| [apps/web](apps/web) · [packages/ui](packages/ui) | Next.js console, guided tour, design tokens and static site |
| [services/neuro](services/neuro) · [ml](ml) · [data](data) | Signal processing, local vault, enrollment, wake checks and experiments |
| [packages/protocol](packages/protocol) · [packages/sdk](packages/sdk) | Validated events, generated types, Stellar authorization and receipt verification |
| [contracts](contracts) · [deployments](deployments) | Rust policies, release Wasm, instance IDs and public evidence |
| [apps/mock](apps/mock) · [apps/agent-sim](apps/agent-sim) · [services/attacks](services/attacks) | Offline engine, agent requests and testnet control cases |

## Tests

Contributors need Node [24.20.0](.node-version), Corepack, uv 0.13.9 and [Rust 1.97.0](rust-toolchain.toml). The [CI workflow](.github/workflows/check.yml) builds the console and contracts, runs checks and opens the Docker walkthrough in a browser.

```sh
make setup
corepack pnpm exec playwright install chromium
make check
make test
make site
```

`make check` includes lint, formatting, schema checks and type checking. `make test` covers Rust and Wasm, SDK, protocol, archived receipts, Python and browser suites. Recording-dependent checks use the [local data cache](data/README.md). For the [paired wallet](docs/UNIFIED_WALLET.md), run `make test-wallet-local` with UNIVERSE and the local Wasm runner installed.

With the Docker console open, `make test-demo` follows Judge Mode and every lab case. In **REPLAYED** this submits disposable testnet transactions and opens each receipt. The stale-heartbeat case waits for the ledger clock. For a fresh replay session, `NOHA_DEMO_PAYMENT=1 make test-demo` exercises a reviewed test payment. These network checks are separate from the offline suite.

## Metrics

[Study designs, counts and limitations](docs/metrics.md) distinguish successful owners from individual readings. These development results use repeated participants.

| Experiment | Observed result | Reproduce |
| --- | --- | --- |
| HEROIC Muse 2 v3.1 | 8/12 wearers unlocked and signed on at least one later visit | `make eval-muse-v3-1` |
| UNIVERSE Muse S v7 | 8/22 field and 7/22 lab wearers passed both checks. Wrong-person matches were 0/722 and 0/840 respectively. 3/21 completed both dates. | `make eval-muse-v7` and `make eval-muse-v7-repeat` |
| Month-apart lab cap | 65–67/75 owner signatures and 0/1,125 other-person signatures per run | `make eval-weighted` |
| Wake gate | On two nights, 82/2,591 and 528/32,391 awake starts passed. Every reviewed start containing a non-wake label was blocked. | `make eval-awake-local` |

Using v7 to enroll a different headset cohort produced 10/330 wrong-person screening matches. That route stays disabled. See the [transfer tests](ml/MUSE_V7.md) and [wake study](ml/AWAKE.md) for the comparison groups and false refusals.

## Security model

The local engine controls matching and signing. The chain verifies signatures, invocation details, spending limits and heartbeat freshness. A compromised engine or forged headset stream can undermine the local checks. Reissuing a credential preserves the signer and cannot invalidate a previously copied backup on its own. Stellar fee payers use Ed25519. Read the [security model](docs/SECURITY.md) and [authorization rules](docs/INTENT.md).

## Privacy

Raw recordings stay in local storage. The browser receives signal summaries and transaction details. Ledger addresses, signatures, amounts and timing are public. Keep recovery kits, personal recordings and the private pairing link local. The [native headset guide](docs/LIVE.md) covers consent, optional persistence and erasure.

## Datasets and licences

The demo uses Richard Sugden's HEROIC Muse 2 recordings (CC BY 4.0) and Gerwin Schalk's PhysioNet EEG Motor Movement/Imagery recording S001R03 (ODC-By 1.0). The first run verifies each download before use. See [dataset credits, checksums and licences](docs/datasets.md) for all studies.

## Tech stack

[Next.js and React](apps/web/package.json), [Python 3.12.13](.python-version), [FastAPI, NumPy and SciPy](pyproject.toml), [Stellar JavaScript SDK](packages/sdk/package.json), [Soroban and OpenZeppelin](contracts/Cargo.toml), and [Stellar CLI 30.0.1](scripts/proof_build.py). The [Docker image](Dockerfile) uses the [pnpm](pnpm-lock.yaml) and [uv](uv.lock) lockfiles.

## Roadmap

- Validate the [live pipeline](docs/LIVE.md) on physical Athena hardware with consenting wearers.
- Repeat the [cross-day and wake studies](docs/metrics.md) on independent cohorts.
- Obtain an independent review of the [vault and account policies](docs/SECURITY.md).

## Team

Alien

## Licence

[Apache-2.0](LICENSE) covers the code. Public recordings retain their [dataset licences](docs/datasets.md).
