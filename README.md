<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img src="docs/assets/logo-light.svg" width="92" height="92" alt="Noha wave">
  </picture>
</p>
<h1 align="center">Noha</h1>
<p align="center"><strong>Your mind is the key.</strong></p>
<p align="center">
  <a href="https://noha.network"><img alt="Live app" src="docs/assets/live-app.svg"></a>
  <a href="https://www.figma.com/deck/bDO2iofSGTORwdUjRqRVZ6/Noha?node-id=5-1345&amp;t=31hxxnA2l7opsPxr-1"><img alt="Pitch deck" src="docs/assets/pitch-deck.svg"></a>
  <a href="https://youtu.be/xZwcbyHzh7s"><img alt="Trailer · 0:45" src="docs/assets/trailer.svg"></a>
  <a href="https://youtu.be/xZwcbyHzh7s"><img alt="Demo video" src="docs/assets/demo-video.svg"></a>
  <a href="#quick-start"><img alt="Run locally" src="docs/assets/run-locally.svg"></a>
</p>
<p align="center">Brain-computer interfaces will change how we use computers. When they become everyday devices, your brain waves could be the most natural way to unlock a wallet and confirm a payment. Noha is that wallet. You can try it today on Stellar testnet.</p>
<p align="center">An EEG match unlocks a signer on your device. A Stellar smart account refuses your payment unless it carries a signed heartbeat from the last 90 seconds.</p>
<p align="center">
  <a href="https://github.com/10xAlien/noha/actions/workflows/check.yml?query=branch%3Amain"><img alt="CI build and test, runs on main" src="docs/assets/ci.svg"></a>
  <a href="LICENSE"><img alt="Apache-2.0" src="docs/assets/licence.svg"></a>
  <a href="deployments/testnet.json"><img alt="Stellar testnet" src="docs/assets/testnet.svg"></a>
</p>

<a id="30-second-judge-path"></a><a id="try-it-in-5-minutes"></a>

## Try it

This release is for people who evaluate wallets. It lets you test how a brain recording gates a payment signer and check each result on a public ledger. You need a browser, but no headset and no wallet of your own.

> [!IMPORTANT]
> Transactions are real and use free test XLM on Stellar testnet. The brain recordings are public and replayed, so they can't prove that a person is present. Anyone who uses your browser profile can replay them too. Noha is unaudited. Never use it with real funds.

**[Open Noha](https://noha.network/?view=onboarding)**, or start Docker, run `make demo` in a clone of this repository and open [localhost:3000](http://localhost:3000). [Quick start](#quick-start) covers Docker, ports and problems. Then choose one.

- **Judge Mode** is a guided tour. It sends nothing.
- **Create and fund** makes a disposable wallet. Its payments are real testnet transactions.

### Your first payment

1. **Enroll** participant **5** with **Visit 2**. Your browser makes a random signing key. **Testnet** at the top opens the page that says what is real and what is replayed.
2. **Unlock** with **Visit 4**. Keep the **2 XLM** daily agent limit and select **Create and fund**. Friendbot funds a helper, which sends **10 test XLM** to your new smart account and pays its fees.
3. Open **Agent guardrails** and copy the address under **Allowed merchant**. It belongs to your own helper.
4. Open **Send**, paste the address and enter **0.25**. Select **Review payment**, check the amount and the full address, then select **Approve with EEG**. The balance falls from **10.00** to **9.75 XLM**.
5. Open **History**. **Heartbeat** and **Sent** are two separate transactions. Select a name for its full hash, ledger and result, or the link for Stellar Expert.

This is a payment from you to your own helper. It is not a deposit from outside. For that, use two wallets.

### Pay between two wallets

1. Open Noha in another browser profile and create a second wallet the same way. Both replay the same recording, but each makes its own key and gets its own address.
2. Copy the first wallet's `C…` address from **Receive**. Send **1 XLM** to it from the second wallet. A new first wallet goes from **10** to **11 XLM**.
3. From the first wallet, send **0.25 XLM** back to the second wallet's `C…` address. The first wallet now holds **10.75 XLM**.

Any testnet wallet that can pay a contract address works as the second one. In [Stellar Lab](https://lab.stellar.org/), select **Testnet** and invoke `transfer` on the native XLM contract `CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC`. Set `from` to your funded testnet sender, `to` to Noha's `C…` address and `amount` to `10000000` stroops for 1 XLM. Sign with the sender and submit. A classic payment form that accepts only `G…` destinations cannot pay a smart account.

### Then try to break it

- **Attack Lab.** Select **Run** beside **Forged signature**. **Refused** opens the failed transaction on Stellar Expert. It proves that Stellar refused that authorization. It cannot show who was at the keyboard. **Run all ten** tries the rest.
- **Your agent.** In **Agent guardrails**, select **Pay as agent** for **0.10 XLM**. It needs no heartbeat. It can pay only your helper, up to your daily limit, until it expires or you revoke it. [Compare it with your own payment](docs/BROWSER_RECEIPTS.md#compare-your-payment-with-the-agents).
- **Backup.** In **Security**, select **Export backup**. Keep the recovery code private and apart from the file. **Sign out**, reload and **Unlock** with **Visit 5**. The address is unchanged. The backup also [opens the same account in another browser](docs/BROWSER_RECEIPTS.md#restore-in-another-browser).
- **Transparency** shows the evidence behind each check.

## Verify on-chain

A build of this release made this wallet on 28 December 2026. Stellar RPC returned the code of both contracts, and it matches the [release checksums](contracts/release/SHA256SUMS).

| What happened | On Stellar testnet |
| --- | --- |
| **Create and fund** made a [Guarded account](contracts/noha-guarded/README.md) | [`CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY`](https://stellar.expert/explorer/testnet/contract/CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY) runs code `f6bf2d77…bab1415b` |
| It trusts the shared [ML-DSA verifier](contracts/mldsa-verifier/README.md) | [`CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y`](https://stellar.expert/explorer/testnet/contract/CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y) runs code `ae3b6217…a4d77293` |
| You sent 0.25 XLM with a fresh heartbeat | `SUCCESS` [`d57c3d77…936b7691`](https://stellar.expert/explorer/testnet/tx/d57c3d77c73a61e5cb0ec27182128f5ea8e773ac726fe8dc6dd126f4936b7691) |
| You sent one stroop 100 seconds after the last heartbeat | `FAILED` [`126ef442…dcb6f21d`](https://stellar.expert/explorer/testnet/tx/126ef4420e90514b6a1311f862b8dac92799ff48759c9a4cc5a0f271dcb6f21d) |
| Your agent sent 0.10 XLM ten seconds later. It needs no heartbeat | `SUCCESS` [`168e4e18…79e09aee`](https://stellar.expert/explorer/testnet/tx/168e4e185f3fbe9db9e67b7a1e9bd4cb268d0cf25b4fa355ab96144a79e09aee) |

[All receipts](docs/BROWSER_RECEIPTS.md) · [Full hashes and how to check your own account](docs/onchain.md#current-wallet) · [Release manifest](deployments/testnet.json)

Testnet erases its history from time to time, so a link can stop working. Your own wallet leaves new receipts.

### The studies behind the match

| Study | Result | Limit |
| --- | --- | --- |
| HEROIC, a headband | 8 of 12 people passed both readings on at least one later visit | The demo offers only visits that passed |
| UNIVERSE, another headband | 3 of 21 people passed both checks on both dates | The other 18 did not |
| Month-apart lab cap | 65–67 of 75 owner attempts passed, and 0 of 1,125 by others | The same 16 people supplied every attempt. This is not the wallet's error rate |

These are small studies of repeated recordings. [Methods, failures and limits](docs/metrics.md)

## Demo video

[Watch on YouTube](https://youtu.be/xZwcbyHzh7s) (0:45). The **Trailer** and **Demo video** badges open this same video. It shows the interface with sample data. One screen in it says **Four checks on every payment**. Those four are for payments you approve. Your agent has limits of its own. The [live app](https://noha.network/?view=onboarding) sends real Stellar testnet transactions.

## Quick start

You need Docker with Compose. Start it, then run these from the repository root.

```sh
make doctor
make demo
```

`make doctor` checks Docker, Compose, ports 3000 and 8787, the testnet RPC and Friendbot. Each line that starts with **FIX** says what to do. If it can't reach Docker, run `docker context show` to see which daemon your terminal uses and `docker info` to see whether that one is running. Any local daemon works.

When `make demo` prints **Open http://localhost:3000**, open [that address](http://localhost:3000) and follow [Try it](#try-it). Without Make, use `docker compose up`. Both build the [same service](compose.yaml). The first build downloads a Node image and the packages. [Measured start-up times](docs/BROWSER_RECEIPTS.md#how-long-it-takes) say what was cached. Public EEG features ship with the app. Press Ctrl-C to stop.

The wallet needs no API keys, environment file, local Stellar installation or private recording. If a confirmation takes longer than expected, check **History** before submitting again.

### Optional overrides

Use shell variables or copy [.env.example](.env.example) to `.env`. Run `make demo` again after a change. Vercel requires no variables.

| Variable | Default | Effect |
| --- | --- | --- |
| `NOHA_PORT` | `3000` | Local web port. The browser keeps a separate wallet for each address, so a new port starts without yours. Export a backup first. |
| `NOHA_MOCK` | `0` | Set to `1` to run the offline simulator with synthetic signals and no testnet submissions. |
| `NOHA_ENGINE_PORT` | `8787` | Loopback port reserved by Compose for the optional mock engine. |
| `NOHA_BROWSER` | Auto | Optional Playwright channel for `make test-journey`. Uses installed Chrome on macOS or Playwright Chromium. |
| `NOHA_EXPECT_MODE` | Unset | Optional test assertion. Set to `MOCK` when running `make test-demo` against the offline simulator. |

### Returning to your wallet

Use the same browser profile and address. `localhost:3000`, `127.0.0.1:3000` and `noha.network` each keep their own wallet. **Unlock** with a later visit of your enrolled participant. **Sign out** locks the current session. The encrypted vault in IndexedDB survives a reload. Docker also saves a ciphertext copy in the `vaults` volume. Its device key stays in the browser.

Export a backup after creating the account. For a new profile, device or URL, choose **Restore backup**, supply the encrypted ML-KEM file and separate recovery code, then unlock with a later recording. [One run between two browsers](docs/BROWSER_RECEIPTS.md#restore-in-another-browser) kept the same account and signer. We have not tried it on a second computer or a phone. **Reset demo data** erases the local wallet and cached history. It cannot erase public ledger entries or a downloaded backup.

### Troubleshooting

Each error says what happened and what to do next. The small line below it holds the exact Stellar, RPC or Friendbot code.

| Message | Cause | Next step |
| --- | --- | --- |
| **Friendbot could not fund your helper** | The testnet faucet is down or busy. Your account plan is saved. | Wait a few minutes, then select **Try again**. |
| **Stellar testnet is not answering** or **is limiting requests** | The public RPC is down or rate-limits your network. The app has already retried for about 15 seconds. | Check your connection, then select **Try again**. |
| **Stellar has not confirmed this transaction yet** | The transaction was sent, but no ledger has included it. | Check **History** before you send again, or [ask Stellar RPC](docs/BROWSER_RECEIPTS.md#check-a-transaction-without-the-explorer). |
| Stellar Expert shows **Transaction not found** | The explorer has not indexed the transaction yet. | Select the row's name in **History** for the result, or [ask Stellar RPC](docs/BROWSER_RECEIPTS.md#check-a-transaction-without-the-explorer). |
| **Stellar reset its testnet** | A [testnet reset](https://developers.stellar.org/docs/networks) erased every account and contract. | Select **Resume setup**. The app deploys the verifier from the committed Wasm and creates your wallet again at the same address. Earlier balances and receipts are gone. |
| `make demo` does not start | Docker is not running or a port is taken. | Run `make doctor`. |

Testnet archives contract data that nobody extends. A [daily workflow](.github/workflows/testnet.yml) reads from every published contract and extends whatever expires within 30 days. Run the same check with `make testnet-health`. It needs no secrets, because a new Friendbot account pays.

## What it is

Noha is a browser wallet with a local ML-DSA-44 signer and a [Stellar smart account](contracts/noha-guarded/README.md). The account is created once. Each payment has its own recipient, amount and authorization. You can send up to the available balance to an existing testnet account or contract.

Noha is for the first people to wear a brain-computer interface every day. Their face and voice can already be copied. Their brain waves don't show up in a photo or a call.

## Why it matters

A background agent can keep asking a wallet to spend after its owner leaves. Noha gives delegated spending a merchant, an expiry and a daily budget. The account also refuses your own payment when your last signed heartbeat is more than 90 seconds old. Compare the [accepted payment and expired attempt](deployments/expiry.json), or repeat the boundary check with `make proof-control`.

## How it works

```mermaid
flowchart LR
  A["HEROIC return reading A"] --> B["Match enrollment"]
  B --> C["Unlock encrypted vault"]
  C --> D["Review amount and recipient"]
  D --> E["HEROIC reading B and BOAS wake check"]
  E --> F["Local ML-DSA-44 signer"]
  F --> G["Signed heartbeat"]
  F --> H["Signed transfer"]
  G --> I["Guarded smart account"]
  H --> I
  I --> J["Stellar testnet receipt"]
```

The [browser matcher](apps/web/src/lib/browser/replay.ts) compares one later reading to both enrollment readings. Signing checks a second, disjoint reading from that visit. A separate [BOAS replay](docs/datasets.md) supplies 11 wake checks over 80 recorded seconds. Each pair of 30-second windows must meet the trained threshold. Public replay cannot establish physical presence or consent.

The [account](contracts/noha-guarded/src/lib.rs) measures heartbeat age using ledger time. It verifies the signed invocation through the [ML-DSA verifier](contracts/mldsa-verifier/src/lib.rs). The helper covers fees even when the smart account sends its full balance.

## Features

- **Wallet and History** read the native XLM balance, transfer events and transaction receipts through [Stellar RPC](apps/web/src/lib/browser/history.ts). The browser keeps an encrypted history cache so observed entries survive RPC retention. A new browser cannot reconstruct unseen events outside that window.
- **Security** shows your signer commitment and controls the encrypted backup. Keep the file and recovery code separate.
- **Agent guardrails** read the account's on-chain allowance, spending and expiry. The agent can pay only the helper for 30 days. The budget resets at 00:00 UTC. Revocation on this account is permanent.
- **Transparency** links the wallet to its ledger evidence and separates replay examples from [measured results](docs/metrics.md).

## Run modes

| Mark | Source | Actions |
| --- | --- | --- |
| **Testnet** | Hosted app or `make demo` | Browser matching, wake screening, local ML-DSA signing and real Stellar testnet transactions |
| **MOCK** | `NOHA_MOCK=1 make demo` or `make dev` | Synthetic signals, simulated balances and local controls. No ledger submissions. |
| **LIVE** | `make live` on the host with a [Muse S Athena and local LSL publisher](docs/LIVE.md) | Consent, contact checks, measured wake state, blink prompts and local signing. Physical headset validation remains open. |

In the wallet, **Transparency** lists what is replayed, local, drawn, simulated or on testnet. **Simulated** marks the software admin factors used for real agent revocation and a fee-payer compromise that assumes access to a test key. The EEG controls use deliberately modified inputs. The website's [heartbeat window](https://noha.network/site/how-it-works#step-5) is an illustration. The [recorded walkthrough](apps/web/src/app/demo/page.tsx) uses simulated payments. The two-minute research film covers an earlier lab study. A wake estimate cannot establish a medical diagnosis.

## Attack Lab

**Run** submits a real testnet attempt against your smart account. A failed transaction still has a hash. Select **Refused** to open it on Stellar Expert and check inclusion. The stale-heartbeat case takes more than 90 seconds and needs at least one stroop in the account. If you sent the full balance, use **Receive → Fund with Friendbot** first.

| Scenario | What the test demonstrates |
| --- | --- |
| Impostor, replayed EEG, synthetic EEG | The browser rejects another participant, the enrollment recording and a zero feature vector |
| Edited signal, locked device, helper integrity | The browser rejects reordered features, signing after lock and a changed encrypted record |
| Forged signature | The verifier rejects an altered ML-DSA signature |
| Signature replay | A second invocation reuses consumed authorization |
| Stale heartbeat | A signed transfer arrives outside the 90-second window |
| Quantum break **(simulated)** | Control of the fee payer alone cannot authorize a wallet payment |

For the first six checks, the [local gate](apps/web/src/lib/browser/vault.ts) verifies the refusal and the [transaction runner](apps/web/src/lib/browser/chain.ts) submits a heartbeat without valid owner authorization. The receipt proves the authorization failure. The EEG decision stays local. The offline simulator produces no explorer links for new attempts.

## Archived V1 evidence

The first version used one account contract with separate policies. The wallet no longer uses them. Testnet history expires, so `make verify-archive` checks the signed copies offline.

[Earlier payment and ten Attack Lab receipts](docs/DEMO_RECEIPTS.md) · [Archived ledger journal](docs/TRANSACTIONS.md) · [V1 contracts](contracts/README.md)

| V1 contract | Stellar testnet ID |
| --- | --- |
| Presence policy | [`CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4`](https://stellar.expert/explorer/testnet/contract/CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4) |
| Spending policy | [`CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54`](https://stellar.expert/explorer/testnet/contract/CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54) |
| Recipient allowlist | [`CBG5GKKUM4AXNLUTVV6FBXJ5LN535YWW5CVWQZUPVDAQZZUTT5YL6HNC`](https://stellar.expert/explorer/testnet/contract/CBG5GKKUM4AXNLUTVV6FBXJ5LN535YWW5CVWQZUPVDAQZZUTT5YL6HNC) |
| Factory | [`CC4NECSLEFMBVTM7H22LNZFMIIIFFZKDJT7K4P5OCJWHRC3MCNRTKUYV`](https://stellar.expert/explorer/testnet/contract/CC4NECSLEFMBVTM7H22LNZFMIIIFFZKDJT7K4P5OCJWHRC3MCNRTKUYV) |
| Reference account | [`CBZOCZRNSA5OXODPGXEEJINEKKGFZUPEMNTTQRSJ3NIFIBFULNEYARNP`](https://stellar.expert/explorer/testnet/contract/CBZOCZRNSA5OXODPGXEEJINEKKGFZUPEMNTTQRSJ3NIFIBFULNEYARNP) |

The factory's reference account is unfunded. See the [Muse payment](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc) and the [expired payment](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910). `make verify-console FILE=proof.json` checks a downloaded proof.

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

The [browser wallet](apps/web/src/lib/browser) runs without a server session. Its [interface](apps/web/src/noha) is one shell that stays in place from the landing page to the dashboard. The [native console](docs/ARCHITECTURE.md) uses a [shared protocol](packages/protocol/README.md) to communicate with the local engine. [Engineering decisions](docs/DECISIONS.md) record the boundaries between modes and signing paths.

| Path | Responsibility |
| --- | --- |
| [apps/web](apps/web) · [packages/ui](packages/ui) | Next.js console, guided tour, design tokens and static site |
| [services/neuro](services/neuro) · [ml](ml) · [data](data) | Signal processing, local vault, enrollment, wake checks and experiments |
| [packages/protocol](packages/protocol) · [packages/sdk](packages/sdk) | Validated events, generated types, Stellar authorization and receipt verification |
| [contracts](contracts) · [deployments](deployments) | Rust policies, release Wasm, instance IDs and public evidence |
| [apps/mock](apps/mock) · [apps/agent-sim](apps/agent-sim) · [services/attacks](services/attacks) | Offline engine, agent requests and testnet control cases |

## Tests

Contributors need Node [24.20.0](.node-version), Corepack, uv 0.13.9 and [Rust 1.97.0](rust-toolchain.toml). The [CI workflow](.github/workflows/check.yml) runs these checks on every push, opens the Docker walkthrough in a browser and compares seven rebuilt Wasm files with the [release checksums](contracts/release/SHA256SUMS). See its [runs on main](https://github.com/10xAlien/noha/actions/workflows/check.yml?query=branch%3Amain).

```sh
make setup
corepack pnpm exec playwright install chromium
make check
make test
make site
```

`make check` includes lint, formatting, schema checks and type checking. `make test` covers Rust and Wasm, SDK, protocol, archived receipts, Python and browser suites. Recording-dependent checks use the [local data cache](data/README.md). For the [paired wallet](docs/UNIFIED_WALLET.md), run `make test-wallet-local` with UNIVERSE and the local Wasm runner installed.

To run the end-to-end test, leave `make demo` running and open a second terminal. Each run creates a new testnet account, receives an external transfer, sends XLM, reopens the wallet and checks all ten Attack Lab receipts against Stellar.

```sh
BASE_URL=http://localhost:3000 make test-journey
BASE_URL=https://noha.network make test-journey
```

Run `make test-failures` to drive the built wallet over a simulated testnet. It covers the move from the landing page, payments, receipts, the agent, all ten attacks, backup and restore, keyboard use and windows from 320 to 1920 pixels. It then breaks the testnet and checks that the app recovers from archived contracts, outages, refused fees and a reset.

For the offline walkthrough, start `NOHA_MOCK=1 make demo` and run `NOHA_EXPECT_MODE=MOCK make test-demo`. Run `node scripts/check-links.mjs` to check the documentation and app links.

### Static build

Vercel builds from the repository root using [vercel.json](vercel.json). Run `corepack pnpm install --frozen-lockfile` and `corepack pnpm build:wallet` to reproduce the static output in `dist/wallet`. The hosted app uses same-origin scripts and no analytics. Matching, signing, vault access and testnet requests run in the browser.

## Metrics

[Study designs, counts and limitations](docs/metrics.md) distinguish successful owners from individual readings. These development results use repeated participants.

| Experiment | Observed result | Reproduce |
| --- | --- | --- |
| HEROIC Muse 2 v4.2 | 8/12 wearers passed both readings on at least one later visit. The browser demo offers selected successful returns. | `make eval-muse-v4-2` |
| HEROIC Muse 2 v3.1 | 8/12 wearers unlocked and signed on at least one later visit | `make eval-muse-v3-1` |
| UNIVERSE Muse S v7 | 8/22 field and 7/22 lab wearers passed both checks. Wrong-person matches were 0/722 and 0/840 respectively. 3/21 completed both dates. | `make eval-muse-v7` and `make eval-muse-v7-repeat` |
| Month-apart lab cap | 65–67/75 owner signatures and 0/1,125 other-person signatures per run | `make eval-weighted` |
| Wake gate | On two nights, 82/2,591 and 528/32,391 awake starts passed. Every reviewed start containing a non-wake label was blocked. | `make eval-awake-local` |

Using v7 to enroll a different headset cohort produced 10/330 wrong-person screening matches. That route stays disabled. See the [transfer tests](ml/MUSE_V7.md) and [wake study](ml/AWAKE.md) for the comparison groups and false refusals.

## Security model

The browser controls matching and signing in public replay. The native engine performs these checks for a local headset. The chain verifies signatures, invocation details, spending limits and heartbeat freshness. A compromised engine or forged headset stream can undermine the local checks. Reissuing a credential preserves the signer and cannot invalidate a previously copied backup on its own. Stellar fee payers use Ed25519. Read the [security model](docs/SECURITY.md) and [authorization rules](docs/INTENT.md).

## Privacy

The public app ships derived features. It needs no headset access or upload of private EEG. Native raw recordings stay local. Ledger addresses, signatures, amounts and timing are public. Keep recovery kits, personal recordings and the private pairing link local. The [native headset guide](docs/LIVE.md) covers consent, optional persistence and erasure.

## Datasets and licences

The demo uses derived features from Richard Sugden's HEROIC Muse 2 recordings (CC BY 4.0) and a separate Bitbrain Open Access Sleep recording by López-Larraz et al. (CC0). The browser checks the [pinned SHA-256](apps/web/src/lib/browser/replay-manifest.json) before matching. `make verify-browser-replay` [rebuilds the features](docs/datasets.md#reproduce-it) from the public recordings and compares them. See [dataset credits, checksums and licences](docs/datasets.md) for all studies.

## Tech stack

[Next.js and React](apps/web/package.json), [Python 3.12.13](.python-version), [FastAPI, NumPy and SciPy](pyproject.toml), [Stellar JavaScript SDK](packages/sdk/package.json), [Soroban and OpenZeppelin](contracts/Cargo.toml), and [Stellar CLI 30.0.1](scripts/proof_build.py). The [Docker wallet](Dockerfile) uses the [pnpm lockfile](pnpm-lock.yaml). The mock engine also uses the [uv lockfile](uv.lock).

## Roadmap

- Validate the [live pipeline](docs/LIVE.md) on physical Athena hardware with consenting wearers.
- Repeat the [cross-day and wake studies](docs/metrics.md) on independent cohorts.
- Obtain an independent review of the [vault and account policies](docs/SECURITY.md).

## Team

Alien

## Licence

[Apache-2.0](LICENSE) covers the code. Public recordings retain their [dataset licences](docs/datasets.md).
