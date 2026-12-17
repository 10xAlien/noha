# Guarded V2 in the local wallet

A recorded EEG approval now exercises the compiled Guarded V2 account, ML-DSA verifier and native XLM asset contract on a disposable Soroban ledger. The [browser wallet](../services/neuro/noha/replay_vault.py) updates its simulated balance only after a complete successful host run. All calls stay on this computer.

## Run the payment

With dependencies and data cached, run `make wallet-local` from the repository root. The [offline builder](../scripts/guarded_build.py) verifies the pinned Stellar CLI 30.0.1 archive in `.cache/cli`. Cargo uses the local dependency cache, the pinned Rust toolchain and its wasm32v1-none target. The default [Muse v7](../ml/MUSE_V7.md) uses pinned UNIVERSE Lab 1, Lab 2 and Wild files. Set `NOHA_MUSE_V6=1` for the earlier roster study. See the latest [paired wallet tests](UNIFIED_TRANSACTIONS.md). The launcher opens a private localhost link, which pairs the browser tab with this engine.

1. Enroll participant 117 from Lab 1. Record the signer commitment separately for independent verification.
2. Try participant 101 for Field A. The vault should stay locked. Return to 117 and unlock with Field A.
3. Review a local payment. Select Leo and enter an amount within the remaining allowance. Approve with Field B.
4. Open Attack Lab and run the contract checks. The host reconstructs that payment from the saved proof, exercises both success and refusal paths and leaves the wallet balance unchanged.

Each replay instruction binds the signer, reviewed amount in stroops, recipient, order, recording selection, unlock receipt digest, expiration, opening state, passkey fingerprint when applicable and a random nonce. The [bridge](../services/neuro/noha/guarded_local.py) derives a private network ID from that instruction. This also binds both AddressV2 authorizations to the same review. The unlock reading recovers the heartbeat signer, and the separate payment reading recovers the transfer signer. The engine reuses the two public recordings to sign both the local receipts and the contract calls. Two readings supply all four signatures.

| Rule | Contract authorization |
| --- | --- |
| 0 | ML-DSA heartbeat |
| 1 | Direct payment up to 100 XLM in cumulative daily spending, with fresh heartbeat and ML-DSA |
| 2 | Direct payment taking daily spending above 100 XLM, with the same checks plus a WebAuthn owner assertion |
| 4 | Approved agent escalation above the 50 XLM agent budget, with the agent signature and the same payment factors as direct spending |

The shared daily cap is 200 XLM. A high payment requires a registered passkey on **http://localhost:3000**. The verifier pins this exact origin. The [WebAuthn policy](PASSKEY.md) rejects unsupported authenticator data. Named contacts use their configured G addresses. Agent merchant names without a G address map deterministically to local fixture addresses. The engine checks the pending request and merchant allowlist before initializing that merchant in the host.

## What the host checks

The [Rust host](../contracts/noha-guarded/examples/agent/wallet.rs) initializes a fresh ledger with the signed opening balance and daily spending totals. A mock funding authority supplies the fixture balance. The recipient starts with a 10 XLM reserve. The host clears funding permissions and checks real account authorizations for each attempt.

1. Refuse the payment before a heartbeat.
2. Verify the enrolled signer's heartbeat.
3. On an independent snapshot, reject the same signed payment when the heartbeat is 91 seconds old. Its nonce is still unused.
4. On the original ledger, change the amount by one stroop. Require rejection and unchanged balances.
5. Transfer the reviewed amount once. Check sender, recipient, shared spending and agent spending.
6. Reject a duplicate and verify balances and counters again.

Ledger time is simulated. The public recordings demonstrate recovery of the enrolled key. Hardware liveness requires separate [headset tests](LIVE.md). This per-payment host trusts the local wallet's initial state and executable files. It does not maintain a network account or prevent rollback of an older wallet snapshot. The agent and guardian of each payment fixture use disposable software keys. The [recovery drill](#recovery-and-revocation-drill) tests administrative operations separately.

## Reproduce and audit

The nine Python checks include one-stroop precision, prior spending, tampered evidence, missing host, origin restrictions, wrong wearer, software ES256 assertions, escalation and a cross-day public EEG payment. Use the default local port for passkey tests.

```sh
make guarded-local-build
NOHA_TEST_GUARDED=1 NOHA_TEST_GUARDED_MUSE=1 NUMBA_NUM_THREADS=1 \
  .venv/bin/pytest -q services/neuro/tests/test_guarded_local.py
```

Each new payment writes a local instruction journal in `.cache/replay-transactions/` and a separate sequence of host actions in `.cache/guarded/local.md`. Host values use stroops. For direct Python tests the wallet journals live under `.cache/guarded/tests/` and `.cache/guarded/muse/`. The wallet journal records whether the payment committed. An engine interruption can leave a completed host simulation without a wallet update.

The browser receipt verifies the local review. The separate local file `.cache/guarded/<digest>.json` also contains the signed contract proofs and opening state. These files contain public keys, signed instructions and any passkey assertion. Keep them private. They persist independently of wallet deletion and portable restore. To verify a saved proof against a trusted enrollment commitment, set `DIGEST` and `COMMITMENT` to the two 64-character hex values and run the following command. It recreates the ledger, performs the checks and appends a recheck to the journal.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m noha.guarded_local \
  ".cache/guarded/$DIGEST.json" --commitment "$COMMITMENT"
```

## Muse and passkey browser check

The [Chrome test](../tests/guarded-passkey.spec.ts) enrolls participant 117 and unlocks with Field A through the paired API. It registers a disposable virtual CTAP2 authenticator through Security and verifies that a request missing its assertion cannot spend 120 XLM. The browser reviews 120 XLM to Ada and approves with one WebAuthn assertion and Field B. The test downloads the receipt, checks the ML-DSA signature against the enrollment commitment, verifies the bound WebAuthn assertion and runs the four Attack Lab checks again. Chrome supplies the user verification flag in this test.

The [isolated launcher](../playwright.passkey.config.ts) gives Chrome two private loopback listeners on ports 3057 and 8844. Chrome maps the regular wallet hostnames to these ports within the test process. The browser and Wasm both use the real WebAuthn origin `http://localhost:3000`. The test checks the listener addresses before pairing or enrolling, leaves existing services untouched and closes its own processes on exit.

```sh
make build
NOHA_E2E=passkey NOHA_TEST_PAIR="$(openssl rand -hex 32)" NOHA_BROWSER=chrome \
  corepack pnpm exec playwright test --config=playwright.passkey.config.ts \
  --output=.cache/unified/passkey-output
```

### Chrome journal · 17 December 2026 UTC

The unlock digest was `469ce14f9b39dbf8bda983d9462b203a923013309c6cb400077574d6e9d5fd6b`. The payment and recheck used `d96a03af0b83494e014afa3d0eac1753f2430570c73362b2579b5b5400434d17`. All amounts refer to isolated local XLM. The account started with 500 XLM. The recheck used another copy of that opening state.

| UTC | Operation | Outcome |
| --- | --- | --- |
| 21:06:01.977 | Lab 1 enrollment | Completed |
| 21:06:04.774 | Field A unlock | Verified |
| 21:06:08.469 | Virtual passkey registration | Completed |
| 21:06:08.503 | 120 XLM without passkey | Refused, 500 XLM remained |
| 21:06:10.971 | 120 XLM to Ada with Field B and passkey | Verified, 380 XLM remained |
| 21:06:13.024 | Attack Lab recheck | Verified, wallet still held 380 XLM |

| Approval UTC | Recheck UTC | Host call | Both results |
| --- | --- | --- | --- |
| 21:06:10.969 | 21:06:13.018 | Fixture funding, 500 | Funded |
| 21:06:10.969 | 21:06:13.018 | Transfer 120 before heartbeat | Refused |
| 21:06:10.969 | 21:06:13.019 | Heartbeat | Verified |
| 21:06:10.969 | 21:06:13.023 | Transfer 120 at 91 seconds | Refused |
| 21:06:10.969 | 21:06:13.024 | Edited amount, 119.9999999 | Refused |
| 21:06:10.969 | 21:06:13.024 | Rule 2 transfer, 120 | Verified, 380 remained |
| 21:06:10.970 | 21:06:13.024 | Duplicate transfer | Refused |

## Local payment test journal

These are the original direct bridge runs from 17 December 2026 UTC. All amounts use local XLM. A recheck runs the same receipt on another disposable ledger without changing the wallet. The first controls required missing-heartbeat and duplicate denials. The final controls also required expiry and a one-stroop edit denial. Every successful row includes fixture funding, a verified heartbeat, one transfer and all indicated denials. Each test started with a new credential. Within each spending test the 86 XLM request used the same credential as the preceding one-stroop or 50 XLM payment. Both Muse tests used the same participant's recordings.

| UTC | Source | Run | Rule | XLM | Balance | Controls | Instruction digest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20:52:52.572 | Synthetic | Check | 1 | 25 | 475 | 2 | `6ac1442879efa76e7c36bffcfdfc89f818475639d5fbac1b27b1be75fbe6d177` |
| 20:54:25.464 | Synthetic | Check | 1 | 0.0000001 | 499.9999999 | 2 | `fd7f7d3d56b51ba1daebcaf4daf7ef1034f63b3865cf3e841d0af583693e0525` |
| 20:54:25.538 | Synthetic | Recheck | 1 | 0.0000001 | 499.9999999 | 2 | `fd7f7d3d56b51ba1daebcaf4daf7ef1034f63b3865cf3e841d0af583693e0525` |
| 20:54:25.614 | Synthetic | Check | 4 | 86 | 413.9999999 | 2 | `88ec5bff8b7c42727af672569d86dd1d11a08c0f2e8abd3d5c1386589edb96fc` |
| 20:54:25.699 | Synthetic | Check | 1 | 50 | 450 | 2 | `b6cc2e0554352ae80e21482d469ab64f318fafe2668755288de218e75d18b93a` |
| 20:54:25.788 | Synthetic | Check | 2 | 86 | 364 | 2 | `2853942018eb7caa05b0eda61dfc6bb03c4d69a436c730ee3c1794156cc0ac9d` |
| 20:54:25.872 | Synthetic | Check | 1 | 50 | 450 | 2 | `91d93bb757027ef7f38aa868028f5c7424931687f7d8426ccfa6317fc5dc2a75` |
| 20:54:25.956 | Synthetic | Check | 4 | 86 | 364 | 2 | `f9d3fca3be237372e450eb4d65822a04ae516bf2946517a5034204700d1c90fb` |
| 20:54:52.393 | Muse 117 | Check | 1 | 12.3456789 | 487.6543211 | 2 | `90b52ac6bdda2bc221f55e504c3932769409e4e72fbd446f63e0e40ab910063c` |
| 20:54:52.485 | Muse 117 | Recheck | 1 | 12.3456789 | 487.6543211 | 2 | `90b52ac6bdda2bc221f55e504c3932769409e4e72fbd446f63e0e40ab910063c` |
| 20:56:20.175 | Muse 117 | Recheck | 1 | 12.3456789 | 487.6543211 | 4 | `90b52ac6bdda2bc221f55e504c3932769409e4e72fbd446f63e0e40ab910063c` |
| 20:57:33.611 | Synthetic | Check | 1 | 0.0000001 | 499.9999999 | 4 | `fe2cf46d543d2c631a69d844e92fd80f9d2902f21ec36d8e77e874d7caa98556` |
| 20:57:33.716 | Synthetic | Recheck | 1 | 0.0000001 | 499.9999999 | 4 | `fe2cf46d543d2c631a69d844e92fd80f9d2902f21ec36d8e77e874d7caa98556` |
| 20:57:33.829 | Synthetic | Check | 4 | 86 | 413.9999999 | 4 | `6ff4a0b9633c4780416fe79357776484d828e81fff7374d0b93896f94a55a77b` |
| 20:57:33.952 | Synthetic | Check | 1 | 50 | 450 | 4 | `ec10566072cf1c2d899948d7804f2cef49b624ec82c717f1b3b88ebce8c69687` |
| 20:57:34.076 | Synthetic | Check | 2 | 86 | 364 | 4 | `94054b2ebc0b9587d659515b9ea4b15e2b839f5f9243d28acef55b55fd6e252b` |
| 20:57:34.208 | Synthetic | Check | 1 | 50 | 450 | 4 | `2183b6a91278522bcce611bf3d0541722215917e46dd480215e0896dcc5402fa` |
| 20:57:34.328 | Synthetic | Check | 4 | 86 | 364 | 4 | `0f0d97cb0483a32167eb4092dd0b1a14f81157691e2b509869ccf3e0013c2cdf` |
| 20:58:07.515 | Muse 117 | Check | 1 | 12.3456789 | 487.6543211 | 4 | `87140c7fffa300048b5f2f0536ba40ddc754c86b7e01a93bda6e99e6c8c63c39` |
| 20:58:07.619 | Muse 117 | Recheck | 1 | 12.3456789 | 487.6543211 | 4 | `87140c7fffa300048b5f2f0536ba40ddc754c86b7e01a93bda6e99e6c8c63c39` |

The following attempts stopped before a successful host execution. The unavailable-host test deliberately points at a missing binary. All refusals preserved the wallet balance.

| UTC | Source | Operation | XLM | Result | Check |
| --- | --- | --- | --- | --- | --- |
| 20:54:25.326 | Synthetic | sign | 7.2500001 | Refused (409) | Host unavailable |
| 20:54:25.335 | Synthetic | sign | 100.0000001 | Refused (403) | Passkey required |
| 20:54:25.335 | Synthetic | sign | 7 | Refused (409) | Network mode blocked |
| 20:54:25.615 | Synthetic | sign | 14 | Refused (403) | Passkey required after earlier spending |
| 20:54:25.789 | Synthetic | sign | 64.0000001 | Refused (409) | Daily cap exceeded |
| 20:54:25.957 | Synthetic | sign | 64.0000001 | Refused (409) | Daily cap exceeded |
| 20:54:50.295 | Muse | unlock | — | Refused (403) | 101 tried to unlock 117 |
| 20:57:32.654 | Synthetic | sign | 7.2500001 | Refused (409) | Host unavailable |
| 20:57:32.663 | Synthetic | sign | 100.0000001 | Refused (403) | Passkey required |
| 20:57:32.663 | Synthetic | sign | 7 | Refused (409) | Network mode blocked |
| 20:57:32.686 | Synthetic | sign | 15 | Refused (403) | Wrong wearer |
| 20:57:32.701 | Synthetic | sign | 101 | Refused (409) | Passkey origin mismatch |
| 20:57:33.831 | Synthetic | sign | 14 | Refused (403) | Passkey required after earlier spending |
| 20:57:34.078 | Synthetic | sign | 64.0000001 | Refused (409) | Daily cap exceeded |
| 20:57:34.330 | Synthetic | sign | 64.0000001 | Refused (409) | Daily cap exceeded |
| 20:58:05.840 | Muse | unlock | — | Refused (403) | 101 tried to unlock 117 |

## Recovery and revocation drill

The [compiled Wasm drill](../contracts/noha-guarded/src/test/lifecycle.rs) uses a separate disposable account, test asset units, software ML-DSA keys, a software WebAuthn owner and independent agent and guardian Ed25519 keys. This drill simulates two days using the ledger clock. The first freeze is canceled. A new proposal rotates the signer after exactly one day. The retired signer fails under fresh presence before the replacement pays the same amount. Joint revocation disables the agent through a second day boundary while its original delegation would still be valid. Every refused operation checks unchanged account state, policy configuration and all three balances.

```sh
make guarded-local-build
(cd contracts && cargo test --offline --locked -p noha-guarded --lib \
  test::lifecycle::guarded_wasm_lifecycle -- --ignored --exact --nocapture)
```

Each run writes a new `.cache/guarded/lifecycle-*.md` file. The first run completed all 37 signed calls. The wallet retained 462 units and the merchant and recipient held 6 and 32 units respectively. Time in the table is relative to simulated funding. Daily counters follow the ledger's UTC bucket.

| Nonce | Age (s) | Call | Result | Balance | Merchant | Recipient | Daily | Agent | Revision | Frozen | Revoked |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | Fixture funding 500 | Accepted | 500 | 0 | 0 | 0 | 0 | 0 | false | false |
| 1 | 0 | Agent pays 5 | Accepted | 495 | 5 | 0 | 5 | 5 | 0 | false | false |
| 2 | 0 | Original heartbeat | Accepted | 495 | 5 | 0 | 5 | 5 | 0 | false | false |
| 3 | 0 | Original signer pays 10 | Accepted | 485 | 5 | 10 | 15 | 5 | 0 | false | false |
| 4 | 0 | Propose with owner only | Denied | 485 | 5 | 10 | 15 | 5 | 0 | false | false |
| 5 | 0 | Propose with guardian only | Denied | 485 | 5 | 10 | 15 | 5 | 0 | false | false |
| 6 | 0 | Owner and guardian freeze | Accepted | 485 | 5 | 10 | 15 | 5 | 0 | true | false |
| 7 | 0 | Frozen signer pays 1 | Denied | 485 | 5 | 10 | 15 | 5 | 0 | true | false |
| 8 | 0 | Frozen agent pays 1 | Denied | 485 | 5 | 10 | 15 | 5 | 0 | true | false |
| 9 | 0 | Frozen heartbeat | Denied | 485 | 5 | 10 | 15 | 5 | 0 | true | false |
| 10 | 0 | Cancel different proposal | Denied | 485 | 5 | 10 | 15 | 5 | 0 | true | false |
| 11 | 0 | Cancel without guardian | Denied | 485 | 5 | 10 | 15 | 5 | 0 | true | false |
| 12 | 0 | Joint cancellation | Accepted | 485 | 5 | 10 | 15 | 5 | 1 | false | false |
| 13 | 0 | Stale proposal revision | Denied | 485 | 5 | 10 | 15 | 5 | 1 | false | false |
| 14 | 0 | Spend 1 without renewed heartbeat | Denied | 485 | 5 | 10 | 15 | 5 | 1 | false | false |
| 15 | 0 | Original heartbeat after cancellation | Accepted | 485 | 5 | 10 | 15 | 5 | 1 | false | false |
| 16 | 0 | Joint replacement proposal | Accepted | 485 | 5 | 10 | 15 | 5 | 1 | true | false |
| 17 | 86399 | Recover one second early | Denied | 485 | 5 | 10 | 0 | 0 | 1 | true | false |
| 18 | 86400 | Recover another commitment | Denied | 485 | 5 | 10 | 0 | 0 | 1 | true | false |
| 19 | 86400 | Recover with stale revision | Denied | 485 | 5 | 10 | 0 | 0 | 1 | true | false |
| 20 | 86400 | Recover without owner | Denied | 485 | 5 | 10 | 0 | 0 | 1 | true | false |
| 21 | 86400 | Joint recovery at one day | Accepted | 485 | 5 | 10 | 0 | 0 | 2 | false | false |
| 22 | 86400 | Retired signer heartbeat | Denied | 485 | 5 | 10 | 0 | 0 | 2 | false | false |
| 23 | 86400 | New signer pays 1 before heartbeat | Denied | 485 | 5 | 10 | 0 | 0 | 2 | false | false |
| 24 | 86400 | New signer heartbeat | Accepted | 485 | 5 | 10 | 0 | 0 | 2 | false | false |
| 25 | 86400 | Retired signer pays 15 | Denied | 485 | 5 | 10 | 0 | 0 | 2 | false | false |
| 26 | 86400 | New signer pays 15 | Accepted | 470 | 5 | 25 | 15 | 0 | 2 | false | false |
| 27 | 86400 | Revoke without owner | Denied | 470 | 5 | 25 | 15 | 0 | 2 | false | false |
| 28 | 86400 | Revoke without guardian | Denied | 470 | 5 | 25 | 15 | 0 | 2 | false | false |
| 29 | 86400 | Agent pays 1 before revocation | Accepted | 469 | 6 | 25 | 16 | 1 | 2 | false | false |
| 30 | 86400 | Joint agent revocation | Accepted | 469 | 6 | 25 | 16 | 1 | 2 | false | true |
| 31 | 86400 | Repeated revocation | Denied | 469 | 6 | 25 | 16 | 1 | 2 | false | true |
| 32 | 86400 | Revoked agent pays 1 | Denied | 469 | 6 | 25 | 16 | 1 | 2 | false | true |
| 33 | 86400 | Revoked escalation for 30 | Denied | 469 | 6 | 25 | 16 | 1 | 2 | false | true |
| 34 | 86400 | New signer pays 5 | Accepted | 464 | 6 | 30 | 21 | 1 | 2 | false | true |
| 35 | 172800 | Revoked agent after rollover pays 1 | Denied | 464 | 6 | 30 | 0 | 0 | 2 | false | true |
| 36 | 172800 | New signer heartbeat after rollover | Accepted | 464 | 6 | 30 | 0 | 0 | 2 | false | true |
| 37 | 172800 | New signer pays 2 | Accepted | 462 | 6 | 32 | 2 | 0 | 2 | false | true |
