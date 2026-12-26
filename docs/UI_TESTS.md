# Browser verification and transaction journal

On 17 December 2026 the browser tests used a local mock account and public EEG replay. The opt-in [browser run](TRANSACTIONS.md#browser-payment-with-cross-day-eeg) added five confirmed testnet transactions to the 34 earlier records. The [replay journal](REPLAY_TRANSACTIONS.md#guided-setup-and-wallet-regression) records local enrollments, recoveries, unlocks, signed instructions and refusals. The [local contract journal](LOCAL_TRANSACTIONS.md) covers Wasm calls.

## Paired wallet

`NOHA_PRODUCTION=1 NOHA_BROWSER=chrome make test-wallet-local` after `make build` verifies the private launcher, headset navigation, Lab 1, two return visits, local receipts, recovery and contract controls. The [transaction journal](UNIFIED_TRANSACTIONS.md) covers Chrome on participants 117 and 123 and virtual passkey verification with `NOHA_BROWSER=chrome make test-wallet-passkey`. The [fixture record](UNIFIED_FIXTURES.md) lists simulated browser payments and headset responses.

## Local Authentication and motion

Both local production runs passed all 25 Chrome tests. The [v4.1 Muse flow](../tests/muse.spec.ts) also passed separately for participants 2, 5 and 11. Each enrolled on Visit 2, authorized a payment on Visit 4, restored the original signer and authorized a second payment on Visit 5. All six local payment receipts verified. No testnet operations ran during this update.

The [browser journal](MUSE_V4_1_TRANSACTIONS.md) covers replay instructions and simulated transactions. Tests open Authentication through the landing page and phone navigation, reject a different wearer, verify separate unlock and payment receipts, restore the signer on mobile and require another unlock after encrypted import. The Transparency screen serves the exact local study reports.

The [identity test](../tests/identity.spec.ts) measures radial displacement at 180 bearings on each of four lines. It checks ordering, movement, reduced motion and resumption. The [landing test](../tests/site.spec.ts) checks that the hero signal stops for reduced motion and that the particle field waits for the scroll. Approval keeps all four contours during signing. Hidden tabs and offscreen illustrations pause the drawing loop.

## Earlier wearable release

The [integration journal](INTEGRATION_TRANSACTIONS.md) records every local replay run, mock transfer and simulated demo payment from this release. [All testnet receipts](TRANSACTIONS.md) include 19 additional transactions for two public Muse payments and the Guarded account. The two transfers used the same participant with two different credential profiles. Guarded used separate software credentials.

- 22 production browser tests passed in Chrome, including the live review with a simulated monitor and the isolated demo. The [amount field](../tests/wallet.spec.ts) uses the same neutral underline for pointer and keyboard focus.
- Six replay tests passed. Both current profiles passed the [Muse browser test](../tests/muse.spec.ts) on participant 5. The second visit followed a restore. Importing an encrypted file also required a fresh unlock.
- The [headset tests](../tests/live.spec.ts) exercised one explicit confirmation and cancellation on page exit. The loopback check used a synthetic LSL outlet. A separate Chrome check confirmed no stream access before consent and a locked review when the named outlet was absent.
- Lighthouse measured 100 for accessibility on the landing page, browser demo and Neural Console. The final static export scored 92 for landing performance and 99 for the browser demo. The local console scored 69 under concurrent testing. These scores describe individual runs on this machine.

## Reproduce

Run from the repository root after `make setup`. Leave ports 3000 and 8787 free. Each suite starts its own servers. Replay uses the recording cache described in the [data guide](../data/README.md).

```sh
corepack pnpm exec playwright install chromium
make e2e
make build
NOHA_PRODUCTION=1 make e2e
make test-failures
make test-replay
make test-onboarding
```

The local review used Chrome via `NOHA_BROWSER=chrome`. CI runs the production build in Chromium. The [browser fixture](../tests/mock-session.ts) appends new wallet activity to `.cache/ui-tests/mock-transactions.md` with UTC times, mock IDs, amounts and results. CI copies that Markdown into each run summary. Only the in-memory mock accepts these requests.

| Path | Verified behavior |
| --- | --- |
| [Console and approval](../tests/monitor.spec.ts) | Drowsy blocks signing. Asleep cancels approval. Awake needs a new challenge. Removing the headset clears contact. A fresh approval debits once. |
| [Judge mode and Attack Lab](../tests/monitor.spec.ts) | All eleven steps work by keyboard at 1440 and 390 px. The tour preserves history. All ten local checks return results. A failed request shows an unavailable check. |
| [Identity](../tests/identity.spec.ts) | Practice enrollment pauses on contact loss. Restore rejects the wrong signal or code. Reissue locks the account. |
| [Wallet and agents](../tests/wallet.spec.ts) | Checksum, seven-decimal precision, daily cap, modal focus, history, merchant approval and denial. |
| [Browser wallet](../tests/browser-wallet.spec.ts) | The landing brain becomes the wallet without a blink or a jump, also from further down the page. Scrolling pours it into four waves and back. The recording at sign-in runs in from the left edge and never crosses the words. Enrollment, a refused participant, deposit, payment, agent limit and revocation, all ten attacks, backup and restore. Double clicks and held keys approve nothing. At fifteen window sizes nothing is cut off, covered or overlapping, also with long amounts and failures. A failed or unconfirmed payment keeps its recipient in view. Addresses, keyboard only, the cursor on Send and slow ledgers. |
| [Testnet failures](../tests/failures.spec.ts) | Archived code, faucet and RPC outages, refused fees, an inactive recipient and a testnet reset. Each explains itself and leaves a way on. |
| [Website](../tests/site.spec.ts) | Navigation, mobile width, chapter controls, copy buttons, local fonts and artwork, share cards, evidence links and 404 handling. |
| [Public replay](../tests/replay.spec.ts) | Source labels, archived controls, study cohorts, cross-day enrollment and refusal, restore, signing, downloaded verification, virtual WebAuthn, reissue and mobile agent approval. |

## Browser testnet run

Use `make test-stellar-ui` for the lab replay or `make test-muse-stellar` for headband replay. Each submits five testnet transactions. For review without submission use `make test-onboarding` or `make test-muse-onboarding`. Use `NOHA_INSTANCE=4` to isolate the tests on ports 3004 and 8791, `NOHA_PRODUCTION=1` after `make build` and `NOHA_SCREENSHOTS=1` to save local screen captures. The public [test](../tests/stellar.spec.ts) starts at the landing page and checks that no testnet write occurs before account review.

On 17 December the browser restored the same signer, submitted a setup review and refreshed during deployment. It then submitted one payment review. Friendbot creation, contract deployment, one-XLM funding, heartbeat and one-XLM return all succeeded. The wallet locked, local balance stayed at 500.00 and local transfer history stayed empty. The four downloaded envelopes matched the [public archive](../deployments/console.json). Both ML-DSA signatures verified independently. Five altered copies failed verification when the signer commitment, network, payment envelope, payment hash or wallet was changed. The [Stellar journal](TRANSACTIONS.md#browser-payment-with-cross-day-eeg) records the hashes and fees.

The separate dry run showed a previous signer’s receipt under its own heading, locked the vault at review, unlocked again and returned to the pending review. It made no testnet writes.

## Visual review

Reviewed all 94 [handoff images](design/screens). Compared the 91 original applicable states and the two passkey layouts. The flow map describes navigation. The [replay wallet](RECORDINGS.md) adds optional passkey setup through Security. Its Send screen shows the second factor above 100 XLM for registered accounts. The mock wallet has no passkey step.

The site has a pointer-controlled signal illustration and a captioned, chaptered walkthrough. Text, plots and source labels follow the current [measurements](metrics.md). Long pages grow with the copy. The mock wallet displays no deposit address. Enrollment uses a practice code and saves metadata only.

## Mock browser activity

A reset starts with 1,240 XLM and 46 XLM spent. The [seed history](../apps/mock/wallet.py) contains 1,286 XLM received, a refused 10 XLM to Leo and three debits of 12 XLM to Northwind Air, 9 XLM to ShopBot and 25 XLM to Ada. Each automated case resets separately. A refusal changes no balance. IDs restart with the server.

| Run | Ada · 25 XLM | Northwind Air · 86 XLM | Refusals |
| --- | --- | --- | --- |
| Approval capture 1 | Sent · `mock-intent-5` | — | Second approval stopped at Asleep |
| Approval capture 2 | Sent · `mock-intent-8` | — | Second approval stopped at Asleep |
| Wallet checks 1 | — | Approved · `demo-order` | Separate `demo-order` denied |
| Wallet checks 2 | — | Approved · `demo-order` | Separate `demo-order` denied |
| Integrated development suite | Sent | Approved · `demo-order` | Asleep stopped Ada, separate `demo-order` denied |
| Production · 06:46 UTC | Sent · `mock-intent-14` | Approved · `mock-agent-30` | Asleep stopped Ada, separate `demo-order` denied |
| Development · 06:49 UTC | Sent · `mock-intent-14` | Approved · `mock-agent-30` | Asleep stopped Ada, separate `demo-order` denied |
| Production · 06:52 UTC | Sent · `mock-intent-14` | Approved · `mock-agent-30` | Asleep stopped Ada, separate `demo-order` denied |
| Production · 07:37–07:38 UTC | Sent · `mock-intent-14` | Approved · `mock-agent-30` | Asleep stopped Ada, separate `demo-order` denied |

Ada left 1,215 XLM and 71 XLM spent. The agent approval left 1,154 XLM and 132 XLM spent in its own session. The limit and address checks stopped at review. The mock tour leaves the balance unchanged. See the [cross-day signature journal](REPLAY_TRANSACTIONS.md) for replay payments.

## Mock API fixtures

Each [server test](../apps/mock/test_server.py) uses an isolated wallet. The table records all settlement cases per run of `make check` or `make test`. All amounts are XLM.

| Case | Activity |
| --- | --- |
| UI tour | Ada 3.50 sent once. Early submission and duplicate submission refused. |
| Daily allowance | Ada 153.9999999 and 0.0000001 sent. Ada 1 and Northwind Air 86 refused at the 200 daily cap. |
| Reset | Northwind Air 86 sent. Reset invalidated Ada 10.50 before approval. |
| Presence | For both Drowsy and Asleep, Ada 1 and 2 and Northwind Air 86 stayed unpaid. The previous intents stayed invalid after waking. |
| Expiry | Ada 12 approved at 90 seconds and refused on submission at 90.001 seconds. |

## Integrated mock activity

Each 17 December 2026 production run also stopped a second Ada approval when presence switched to Asleep. IDs repeat because each suite starts a new in-memory wallet.

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T08:26:04.684Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T08:26:35.531Z | mock-agent-30 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T08:26:36.081Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |
| 2026-12-17T08:30:23.106Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T08:30:51.575Z | mock-agent-30 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T08:30:52.158Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

## Weighted enrollment regression

The browser suite verified the landing page, research cards, onboarding, 20-of-30 signal checks, enrollment, refusal of a different participant, unlock, local payment, backup, passkey, reissue and mobile approval. The [replay journal](REPLAY_TRANSACTIONS.md#weighted-replay-and-cap-imports) contains the signed activity. The [imported files trial](IMPORTED_TRIAL.md) covers the local API. The three mock actions below made no network submissions.

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T09:26:15.228Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T09:26:51.822Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T09:26:52.871Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

## Muse v3 browser regression

The [public replay journal](MUSE_TRANSACTIONS.md#muse-v3-in-chrome) lists the two EEG payments, unlocks, refusal and restore. The separate 19-test browser suite recorded these in-memory mock events on 17 December 2026.

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T11:19:08.134Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T11:19:41.252Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T11:19:41.995Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |
