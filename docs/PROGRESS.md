# Noha progress · 2026-12-16

Private development repository [10xAlien/noha](https://github.com/10xAlien/noha). The platform works on main. The visual layer belongs to the UI agent. Check [requests](agents/REQUESTS.md), [decisions](DECISIONS.md) and [UI research](research/ui-direction.md).

## Verified

- [x] Phase 0 bootstrap. A clean temporary clone passed setup, checks and the Next.js production build. Playwright exercised the synthetic controls and the actual replay command at desktop and phone widths. The local commit hook rejects malformed messages.
- [x] All eleven research topics have notes. Protocol v0 is generated from Python and records amendments in its [changelog](../packages/protocol/CHANGELOG.md). The organizer's own rules tabs still need direct confirmation.
- [x] Testnet account slice. The four Wasm files worked together locally. Verified code and instance hashes on a second deployment with no additional submissions. [Testnet receipts](onchain.md) cover payment, invalid signature, expiry and renewal. The current account exposes only the heartbeat and bounded transfer rules.
- [x] Public EEG replay. Local derived bands and flatline checks, plus a [reproducible pilot](../ml/MODEL_CARD.md). False accepts and rejects preclude use as a spending factor.
- [x] Research vault and presence components. Local tests cover independent gate secrets, BCH recovery, ML-DSA, ML-KEM backup, reissue, intent-bound challenges, cooldown and heartbeat eligibility. Testnet integration exercises the vault with synthetic inputs. The tests do not establish human identification or liveness.

## Next work and dependencies

1. Add cross-session evaluation on a suitable, licensed multi-visit corpus. Compare embeddings to the baseline with subject-disjoint calibration and confidence intervals. Keep the recording and signing paths separate while the matcher is unvalidated.
2. Implement and measure actual blink detection. Build authenticated local intent review, protected device storage and a trusted heartbeat sender. The current WebSocket cannot approve spending.
3. Add independent passkey authorization, restricted guardian recovery and timelocked administration in a new account version. The deployed version is immutable. Add merchant and agent rules, and exercise them with real testnet receipts.
4. Integrate the UI worktree when ready. The event monitor is temporary. Full onboarding, transparent metrics, Attack Lab, agent interactions and the guided tour remain open. Mock responses are scripted.
5. Live hardware and personal recording need owner-controlled sessions and consent. Hosting, external publication, final event compliance, a complete accessibility pass and owner submission remain open. Keep the repository private unless the owner changes that instruction.

## Reproduction

Use [the README](../README.md) for the local and testnet commands. The testnet wallet keys were disposable. Do not send funds to any saved address. The original system Stellar CLI was older than required. A separate checksum-verified CLI 30.0.1 was used without replacing it.
