# Noha progress · 2026-12-17

Private development repository [10xAlien/noha](https://github.com/10xAlien/noha). The platform works on main. The visual layer belongs to the UI agent. Check [requests](agents/REQUESTS.md), [decisions](DECISIONS.md) and [UI research](research/ui-direction.md).

## Verified

- [x] Phase 0 bootstrap. A clean temporary clone passed setup, checks and the Next.js production build. Playwright exercised the synthetic controls and the actual replay command at desktop and phone widths. The local commit hook rejects malformed messages.
- [x] All eleven research topics have notes. Protocol v0 is generated from Python and records amendments in its [changelog](../packages/protocol/CHANGELOG.md). The organizer's own rules tabs still need direct confirmation.
- [x] Testnet account slice. The four Wasm files worked together locally. Verified code and instance hashes on a second deployment with no additional submissions. [Testnet receipts](onchain.md) cover payment, invalid signature, expiry and renewal. The current account exposes only the heartbeat and bounded transfer rules.
- [x] Phase 3 model experiments. [Paired linear evaluation](../ml/MODEL_CARD.md), [Braindecode EEGNet](../ml/deep/README.md), [month-apart study](../ml/VISITS.md) and [exploratory follow-up](../ml/PERMANENCE.md). The first two use a different lab dataset from the last two. Cross-visit performance remains inadequate.
- [x] Replay signing flow. `make auth` uses independent blocks, a real BCH gate, ML-DSA verification and negative controls. `make demo` reports the outcome with simulated blink and local-only labels. Replay never demonstrates physical liveness.
- [x] Phase 4 testnet path. `make auth-testnet` signs a fresh heartbeat and payment using public EEG probes. [Receipt verification](INTENT.md) covers the actual invocations and ML-DSA signatures. Expiry and renewal were tested independently with synthetic vectors. [All test transactions](TRANSACTIONS.md) include an intermediate run recovered from ledger history.
- [x] Experimental live input. `make auth-live` requires consent and one named outlet. A synthetic inlet exercised the proof flow. The [hardware path](LIVE.md) remains untested with a wearer.
- [x] Local prototype tests cover reissue, ML-KEM backup, intent-bound challenges, cooldown and heartbeat eligibility. [Recovery evaluation](../ml/RECOVERY.md) found false accepts. The original cross-month model recovered no keys with the legacy gate.
- [x] [Cross-day unlock study](../ml/CROSSDAY.md). New four-position and lab-cap encoders, separate quality and matcher checks, and a calibrated encrypted helper. Fifteen of 16 enrolled. With the joint model, 10 owners verified on both final readings per run, including a backup restore. Six or seven verified on all five. Wrong-person signatures still occurred. These profiles stay offline.
- [x] Phase 7 data layer. Replay exposes [historical cross-month counts](CROSSDAY_METRICS.md) through the existing metrics route. It reads the checked-in aggregates only.
- [x] [New encoder](../ml/PHASE.md) and [shorter probes](../ml/PACED.md). Shape and phase recovered 56/75 signatures with two other-person signatures in 1,125 comparisons per run. A shorter post-heartbeat probe lost genuine attempts. [Consensus](../ml/CONSENSUS.md) improved over a single short reading at the same cutoff.
- [x] [External four-visit study](../ml/LONGTERM.md) revealed 64–65 different-person signatures in 480 comparisons. On [13 reserved people](../ml/HOLDOUT.md), a site-specific transform verified 16/26 genuine attempts and 0/312 other-person attempts. The [encrypted file experiment](LOCAL_VAULT.md) verified 17/26 in a separate issuance with a memory device store.
- [x] [Guarded V2](../contracts/noha-guarded/README.md) locally enforces agent and merchant budgets, passkey escalation, a freeze and delayed signer rotation. [Proof commands](PROOF.md) exercise compiled Wasm with restored cross-day keys and virtual CTAP2. The sequential host waits for heartbeat confirmation before the final EEG check. The [30-second walkthrough](proof.gif) visualizes the recorded result. [Local call logs](LOCAL_TRANSACTIONS.md) stay separate from public receipts.
- [x] [Defensive controls](CONTROLS.md) include simulated blink and contact events, replay denials and pinned historical outcomes. The replay service and [web data reader](../apps/web/src/lib/evidence.ts) distinguish these controls and the two external cohorts. The temporary viewer stays separate.
- [x] Read-only verification checked the 34 public testnet receipts and the regenerated Markdown ledger. [Archived wallet envelopes](INTENT.md) allow separate offline checks. A [private submission draft](submission.md) records the verified scope.

## Next work and dependencies

1. Repeat the sealed protocol on new identities and additional return dates. Test repeatability and false acceptance with a fixed model, cutoff and protected device factor. With consent and hardware, measure genuine repeated wear on multiple days. Improve identity stability and sample quality without tuning on the test participants. Validate blink timing and contact loss on the device. Keep all real spending disabled.
2. Validate a native device store with owner consent. Complete independent intent review and trusted periodic heartbeats. The research store has a failure budget. The live trial signs once and has no persistent identity. Derive mode is deferred because the EEG entropy and stability assumptions are unsupported.
3. V2 needs trusted passkey enrollment and replacement, a controlled origin, early agent revocation and proof of possession for the new signer. The deployed V1 account is immutable. V2 has local evidence only. Complete the remaining defensive controls and the on-chain cost comparison.
4. Integrate the UI worktree when ready. The event monitor is temporary. Full onboarding, transparent metrics, Attack Lab, agent interactions and the guided tour remain open. Mock responses are scripted.
5. Live hardware and personal recording need owner-controlled sessions and consent. Hosting, external publication, final event compliance, a complete accessibility pass and owner submission remain open. Keep the repository private unless the owner changes that instruction.

## Reproduction

Use [the README](../README.md) for the local and testnet commands. The testnet wallet keys were disposable. Do not send funds to any saved address. The original system Stellar CLI was older than required. A separate checksum-verified CLI 30.0.1 was used without replacing it.
