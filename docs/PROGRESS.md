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

## Next work and dependencies

1. Repeat the sealed protocol on new identities and additional return dates. Test repeatability and false acceptance with a fixed model, cutoff and protected device factor. With consent and hardware, measure genuine repeated wear on multiple days. Improve identity stability and sample quality without tuning on the test participants. Validate blink timing and contact loss on the device. Keep all real spending disabled.
2. Build protected device storage, independent local intent review, trusted periodic heartbeats and persistent rate limiting. The current runner signs a single heartbeat and has no persistent identity. Derive mode is deferred because the EEG entropy and stability assumptions are unsupported.
3. Add independent passkey authorization, restricted guardian recovery and timelocked administration in a new account version. The deployed version is immutable. Add merchant and agent rules, and exercise them with real testnet receipts.
4. Integrate the UI worktree when ready. The event monitor is temporary. Full onboarding, transparent metrics, Attack Lab, agent interactions and the guided tour remain open. Mock responses are scripted.
5. Live hardware and personal recording need owner-controlled sessions and consent. Hosting, external publication, final event compliance, a complete accessibility pass and owner submission remain open. Keep the repository private unless the owner changes that instruction.

## Reproduction

Use [the README](../README.md) for the local and testnet commands. The testnet wallet keys were disposable. Do not send funds to any saved address. The original system Stellar CLI was older than required. A separate checksum-verified CLI 30.0.1 was used without replacing it.
