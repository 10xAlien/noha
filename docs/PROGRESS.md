# Verification record

See the [run commands](../README.md), [architecture](ARCHITECTURE.md) and [decisions](DECISIONS.md).

## Wallet redesign · 26 December

- [x] Rebuild the browser wallet and the landing hero from the owner's redesign export over the existing vault, chain and history code. The [decisions](DECISIONS.md) list what was adapted and why.
- [x] Compare twelve desktop and seven phone recordings of the new interface with the export's own, from the landing page through payment, Receive, Security, the agent, History and Transparency.
- [x] Drive the built wallet under its production headers over an in-memory testnet with fourteen [browser](../tests/browser-wallet.spec.ts) and [failure](../tests/failures.spec.ts) tests. They cover the move from the landing page, every wallet action, all ten refusals, restore, keyboard use, double presses, slow ledgers, outages, a testnet reset, and every screen and failure at fifteen window sizes.
- [x] Fix the 13 findings of a separate code review, among them a double click that approved a payment and a refused heartbeat that showed as active. Cover them with tests.
- [x] Pass the same fourteen tests in WebKit and Firefox, and in Chrome behind a local server with the redirects of [vercel.json](../vercel.json).
- [x] Sweep 34 states of the wallet over 470 window sizes in Chrome and 200 phone sizes in WebKit. Nothing is cut off and no text or control touches another.
- [x] Run the whole [testnet journey](../tests/journey.spec.ts) at real speed over the in-memory testnet, including the 90-second heartbeat wait and all ten refusals.
- [x] Audit every wallet screen with axe on desktop and phone until it reports nothing. Fix the heading order, a nested landmark, three button names and a panel that the keyboard could not scroll in Safari.
- [x] Pour the hero brain into the four waves of the scroll story again, and run the recording in from the left edge of wide windows. Eight unit tests and two browser tests hold both.
- [x] Leave the cursor with someone who is already typing a recipient. A rare Firefox failure led to this one, and a browser test holds it.
- [x] Run `make test-journey` on Stellar testnet with the new interface from a local build, then both console payments, the receipts on Stellar Expert and all ten connected refusals.
- [x] Run the six evaluation tests that skip without the OpenNeuro recordings, with the recordings in place. Rebuild all seven contracts and match the release byte for byte.
- [x] Build the Docker wallet from a clean checkout and pass the same testnet journey against its encrypted vault mirror, without the container.
- [x] Put the redesign on [noha.network](https://noha.network) and pass `make test-journey` there. A wallet and a backup made with the previous version both open in it with the same address and balance.
- [x] Build both containers from scratch. Pass the offline walkthrough in one and the whole testnet journey in the other. Replace the wallet's container and open the wallet again from the encrypted copy in its volume.
- [ ] Try the wallet on a physical phone.

## Browser wallet · 18 December

- [x] Verify testnet, GitHub and Vercel access. Stop eleven stale local Noha sessions.
- [x] Run real public replay, wake screening, an encrypted vault and Guarded transactions in the browser.
- [x] Check the static build and the local encrypted mirror. Verify the ten refusals and incoming payments.
- [x] Publish [Noha on Vercel](https://noha.network) with no app environment variables or hosted functions. Verify the CSP and mobile layouts.
- [x] Repeat the deposit in Chrome, send the complete 20 XLM to a second Guarded account and verify zero remaining stroops on testnet.
- [x] Run the production Playwright journey in Chrome. Confirm both deposits, the owner transfer, all ten failed attempts, agent payment and revocation, vault recovery and Judge Mode.
- [x] Run the same journey on a fresh GitHub checkout with `make demo` in 4.8 minutes. The [receipt pairs](BROWSER_RECEIPTS.md) document both successful runs and all 20 refusals.
- [x] Remove only the ciphertext record from a test browser and replace the container. Recover the record from the named volume with the original device key and unlock with a later recording.
- [x] Recheck all 35 published transaction envelopes and wallet IDs against RPC. Confirm 15 successes, 20 refusals and final balances of 10.90, 10.90 and zero XLM.
- [x] Verify the wrong-participant refusal, correct return, video placeholder and deck link on both builds. Check layouts at 375, 768 and 1,280 pixels, all five headers and the absence of third-party scripts.
- [x] Run `make check`, lint, typecheck, static site and wallet builds. Check 1,321 local links and 394 web destinations. Nine DNS errors cleared on retry. Confirm Muse and Wiley separately after automated requests returned 429 and 403.
- [x] Scan browser source, the static export and the staged changes with Gitleaks. Review twelve historical matches covering public identifiers, test expressions and a published checksum.
- [x] Repeat the entire journey after labeling the educational presence switches. Vercel passed in 4.8 minutes and Docker in 5.0 minutes, including ten distinct failed receipts on each. Leave one healthy local Compose service.
- [x] Pass the full test suite twice with 37 Rust tests, 40 JavaScript tests, 861 Python tests and 45 browser tests per run. GitHub CI also passed for the wallet implementation.

## Release verification · 17–18 December

- [x] Read the build and UI briefs from the private project archive, handoff, decisions and verification history. The awake addendum was absent.
- [x] Finish the allowlist and factory, release checksums, reusable testnet bootstrap and reset recovery.
- [x] Connect the recurring heartbeat, agent simulator, Attack Lab receipts, mode labels and guided tour.
- [x] Package Docker replay and explicit mock fallback, doctor, ports and continuous integration.
- [x] Build a static replay of recorded evidence with deployment configuration. Keep the site local.
- [x] Deploy and check the contracts and push the first tested release batch.
- [x] Sign a 0.25 test XLM payment in Chrome. Three heartbeats and the deploy, fund and payment receipts opened on Stellar Expert.
- [x] Check the archive, Markdown links and history for secrets. Recheck the final commits.
- [x] Run 37 Rust, 29 JavaScript, 861 Python and 45 offline browser tests, including startup failures and download retries.
- [x] Confirm all ten testnet refusals on Stellar Expert and by RPC. [Receipts](DEMO_RECEIPTS.md)
- [x] Verify the Docker fallback with all eleven tour steps and ten offline controls.
- [x] Verify loopback Docker startup in a new checkout and the two dataset checksums. The first HEROIC transfer stopped early. Add bounded retry coverage.
- [x] Repeat Judge Mode through Docker on the fresh checkout. Reopen delayed explorer responses separately from submission.
- [x] Verify startup in a second clone with empty recordings and key storage. Both `make demo` and `docker compose up` returned REPLAYED on localhost.
- [x] Confirm the Docker wallet returned 0.25 test XLM, inspect four explorer pages and verify two ML-DSA authorizations offline.
- [x] Match the quick start to the in-memory restore, separate payment recording and reusable Docker testnet payer.
- [x] Run the Docker smoke test separately from the Rust build in the [push workflow](../.github/workflows/check.yml).
- [x] Verify 185 Muse tests with network access blocked. In a checkout without recordings, pass 37 Rust, 29 JavaScript, 829 Python and 31 browser tests. The 32 optional Python checks pass in the full run.
- [x] Finish release documentation, review tracked files, commit and push tested batches.

## Wearable and wallet integration

- [x] [Paired local wallet](UNIFIED_WALLET.md) completed Lab 1 enrollment, wrong-wearer refusal, two return dates, backup recovery, Guarded Wasm payments, local freeze, resume and attack rechecks. A separate virtual passkey test crossed 100 simulated XLM. [Receipts](UNIFIED_TRANSACTIONS.md)
- [x] [Muse v7](../ml/MUSE_V7.md) verified 8/22 field and 7/22 lab wearers with individual enrollment. Three of 21 completed both dates with the same signer. The transfer test identified 10 HEROIC screening errors and keeps v7 enrollment restricted to UNIVERSE.
- [x] [Live approvals](LIVE.md) bind a chosen amount and recipient, recheck wake evidence through confirmation and issue local receipts. Checks used synthetic streams and public data. Physical headset validation remains open.

- [x] [Muse S v6](../ml/MUSE_V6.md) enrolls with Lab 1, unlocks with Field A and signs locally with Field B. Six of 22 field and four of 22 lab wearers completed both steps. [Local receipts](MUSE_V6_TRANSACTIONS.md) cover browser checks.
- [x] The [headset check](LIVE.md) validates dependencies, model hashes and the sample reader offline. The live console shows electrode position, contact history and capture progress.

- [x] [Muse v5](../ml/MUSE_V5.md) completed 13 of 20 HEROIC visits for nine wearers. Six completed every available date. The [additional Muse S transfer](../ml/metrics/muse-v5-transfer.json) completed four field visits and two lab visits. The one-person experiment remains disabled.
- [x] [Live enrollment](LIVE.md) supports opt-in encrypted storage, a fresh unlock after reconnecting and a separate awake, blink-bound proof for a local review. [Local checks](MUSE_V5_TRANSACTIONS.md) cover replay and synthetic streams. Physical Athena validation is open.


- [x] [Muse v4.2](../ml/MUSE_V4_2.md) enrolled all twelve HEROIC wearers with Visit 2. Eight passed a later date, four passed every available date. [UNIVERSE](../ml/WEARABLE_DATES.md) supplies 22 additional Muse S wearers across dates. Local Authentication and Transparency select the profile saved in each credential. [Browser receipts](MUSE_V4_2_TRANSACTIONS.md) cover local authorization.

- [x] [Muse v4.1](../ml/MUSE_V4_1.md) improved from two to four of 12 wearers completing every available return. Three of eight completed both dates. [Independent tests](../ml/MUSE_INDEPENDENT.md) cover two cross-day cap cohorts and one same-day headband cohort.
- [x] [Authentication](MUSE_V4_1_TRANSACTIONS.md) is available on the landing page, in the console and on mobile. Local Chrome runs include an incorrect wearer, two dates, distinct signing readings, receipt verification and backup recovery.

- [x] [Muse v3.1](../ml/MUSE.md) verified both return readings for eight of 12 people on 11 of 20 dates. [V4](../ml/MUSE_V4.md) used one date to fit and enroll. Two people passed on four dates. Both profiles recorded zero other-person signatures across the tested credential sets. The earlier v3 failed a separate short-clip test.
- [x] [Chrome](INTEGRATION_TRANSACTIONS.md) reached both dates on each new profile with participant 5. The tests include refusal, backup import on an empty device, fresh EEG and agent revocation. Replacing an existing vault requires an active unlock.
- [x] [Testnet](TRANSACTIONS.md) confirmed the Muse v3 and v4 payments, a separate software-credential Guarded deployment, escalation, revocation and transfer of the remaining test assets. Offline and RPC checks use the archived public envelopes.
- [x] [Awake-to-sign](../ml/AWAKE.md) measures wake screening on public data. The [headset console](LIVE.md) requires consent, good contact, identity, blink cues and explicit confirmation. Hardware evaluation remains separate.
- [x] [Signal curves](SCORE_CURVES.md) and [recovery](PORTABLE.md) are available in the app. The landing site exports an isolated browser mock with public testnet evidence.

## Verified paths

- [x] [Weighted replay](../ml/WEIGHTED.md) improved five-reading recovery from 8/15 to 10/15. Both final readings verified for 13–14/15. Three fresh credentials per owner recorded 0/1,125 other-person signatures per run.
- [x] [Independent validation](../ml/INDEPENDENT.md) on two disjoint Dortmund groups and one home Muse 2 dataset. A second Dortmund group recorded 18/24 on both returns with Extended and 0/1,104 other-person signatures in each run. The lab model transfer produced false acceptances. The browser uses a separate Muse 2 model.
- [x] [Historical v3 replay](../ml/MUSE.md) enrolled 12 people. Eight unlocked and signed on at least one later date and six succeeded on every available date. Across five credential sets, 275 of 440 other-person comparisons reached key recovery per run and none verified. [Local receipts](MUSE_TRANSACTIONS.md) include two dates and a restored signer in Chrome.
- [x] [Longer local imports](IMPORTED_TRIAL.md) through the CSV reader, restore, unlock and payment receipt API. All 24 people enrolled, 19 unlocked and 18 signed a local transfer.

- [x] [Browser payment](TRANSACTIONS.md#browser-payment-with-cross-day-eeg) from the landing page through enrollment, backup recovery, month-apart unlock, deployment, funding, heartbeat and transfer. The downloaded proof verified offline and against Stellar RPC.
- [x] [Mixed spectral model](../ml/COHERENCE.md). In three runs on the same cohort, eight owners signed all five readings and ten signed both final readings. Other-person signatures fell from 1–3 to 0 per 1,125 attempts. Older vaults use their original profile.

- [x] [Browser review](UI_TESTS.md) covers the Neural Console, approval, Judge mode, enrollment, recovery, wallet, Attack Lab and website. All 25 production browser tests passed, including the isolated demo, the neutral input underline and the headset review. Six public replay tests verified local signing, source labels, study results and the [cross-day wallet](REPLAY_TRANSACTIONS.md). The [interaction journal](UI_TESTS.md#mock-browser-activity) separates in-memory transfers from testnet receipts.
- [x] A clean temporary clone passed setup, checks and the Next.js production build. Playwright exercised the synthetic controls and the actual replay command at desktop and phone widths. The local commit hook rejects malformed messages.
- [x] Testnet account slice. The four Wasm files worked together locally. Verified code and instance hashes on a second deployment with no additional submissions. [Testnet receipts](onchain.md) cover payment, invalid signature, expiry and renewal. The current account exposes only the heartbeat and bounded transfer rules.
- [x] [Paired linear evaluation](../ml/MODEL_CARD.md), [Braindecode EEGNet](../ml/deep/README.md), [month-apart study](../ml/VISITS.md) and [exploratory follow-up](../ml/PERMANENCE.md). The first two use a different lab dataset from the last two. See the measured error rates for each interval.
- [x] Replay signing flow. `make auth` uses independent blocks, a real BCH gate, ML-DSA verification and negative controls. `make demo` reports the outcome with simulated blink and local-only labels. Replay never demonstrates physical liveness.
- [x] `make auth-testnet` signs a fresh heartbeat and payment using public EEG probes. [Receipt verification](INTENT.md) covers the actual invocations and ML-DSA signatures. Expiry and renewal were tested independently with synthetic vectors. [All test transactions](TRANSACTIONS.md) include an intermediate run recovered from ledger history.
- [x] Experimental live input. `make auth-live` requires consent and one named outlet. A synthetic inlet exercised the proof flow. The [hardware path](LIVE.md) remains untested with a wearer.
- [x] Local tests cover reissue, ML-KEM backup, intent-bound challenges, cooldown and heartbeat eligibility. [Recovery evaluation](../ml/RECOVERY.md) found false accepts. The original cross-month model recovered no keys with the legacy gate.
- [x] [Cross-day unlock study](../ml/CROSSDAY.md). New four-position and lab-cap encoders, separate quality and matcher checks, and a calibrated encrypted helper. Fifteen of 16 enrolled. With the joint model, 10 owners verified on both final readings per run, including a backup restore. Six or seven verified on all five. Wrong-person signatures still occurred. These profiles stay offline.
- [x] Replay exposes [historical cross-month counts](CROSSDAY_METRICS.md) through the existing metrics route. It reads the checked-in aggregates only.
- [x] [New encoder](../ml/PHASE.md) and [shorter probes](../ml/PACED.md). Shape and phase recovered 56/75 signatures with two other-person signatures in 1,125 comparisons per run. A shorter post-heartbeat probe lost genuine attempts. [Consensus](../ml/CONSENSUS.md) improved over a single short reading at the same cutoff.
- [x] [External four-visit study](../ml/LONGTERM.md) revealed 64–65 different-person signatures in 480 comparisons. On [13 reserved people](../ml/HOLDOUT.md), a site-specific transform verified 16/26 genuine attempts and 0/312 other-person attempts. The [encrypted file experiment](LOCAL_VAULT.md) verified 17/26 in a separate issuance with a memory device store.
- [x] [Guarded V2](../contracts/noha-guarded/README.md) locally enforces agent and merchant budgets, passkey escalation, a freeze and delayed signer rotation. [Proof commands](PROOF.md) exercise compiled Wasm with restored cross-day keys and virtual CTAP2. The sequential host waits for heartbeat confirmation before the final EEG check. The [30-second walkthrough](proof.gif) visualizes the recorded result. [Local call logs](LOCAL_TRANSACTIONS.md) stay separate from public receipts.
- [x] [Defensive controls](CONTROLS.md) include simulated blink and contact events, replay denials and pinned historical outcomes. The replay service and [web data reader](../apps/web/src/lib/evidence.ts) distinguish these controls and the two external cohorts.
- [x] Read-only verification checked all 58 public testnet receipts and the regenerated Markdown ledger. [Archived wallet envelopes](INTENT.md) allow separate offline checks.
