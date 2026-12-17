# Browser verification and transaction journal

On 17 December 2026 the browser tests used a local mock account and public EEG replay. **Zero network submissions.** The [Stellar journal](TRANSACTIONS.md) records 34 earlier testnet transactions. The [local contract journal](LOCAL_TRANSACTIONS.md) covers Wasm calls.

## Reproduce

Run from the repository root after `make setup`. Leave ports 3000 and 8787 free. Each suite starts its own servers. Replay uses the recording cache described in the [data guide](../data/README.md).

```sh
corepack pnpm exec playwright install chromium
make e2e
make build
NOHA_PRODUCTION=1 make e2e
make test-replay
```

The local review used Chrome via `NOHA_BROWSER=chrome`. CI runs the production build in Chromium. The [browser fixture](../tests/mock-session.ts) appends new wallet activity to `.cache/ui-tests/mock-transactions.md` with UTC times, mock IDs, amounts and results. CI copies that Markdown into each run summary. Only the in-memory mock accepts these requests.

| Path | Verified behavior |
| --- | --- |
| [Console and approval](../tests/monitor.spec.ts) | Drowsy blocks signing. Asleep cancels approval. Awake needs a new challenge. Removing the headset clears contact. A fresh approval debits once. |
| [Judge mode and Attack Lab](../tests/monitor.spec.ts) | All eleven steps work by keyboard at 1440 and 390 px. The tour preserves history. All ten local checks return results. A failed request shows an unavailable check. |
| [Identity](../tests/identity.spec.ts) | Practice enrollment pauses on contact loss. Restore rejects the wrong signal or code. Reissue locks the account. |
| [Wallet and agents](../tests/wallet.spec.ts) | Checksum, seven-decimal precision, daily cap, modal focus, history, merchant approval and denial. |
| [Website](../tests/site.spec.ts) | Navigation, mobile width, chapter controls, copy buttons, local fonts and artwork, evidence links and 404 handling. |
| [Public replay](../tests/replay.spec.ts) | Source labels, archived controls, study cohorts, cross-day enrollment and refusal, restore, signing, downloaded verification, virtual WebAuthn, reissue and mobile agent approval. |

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
