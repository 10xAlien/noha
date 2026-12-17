# Decisions

## 2026-12-16 · Foundation

- Adopt the brief's default Apache-2.0 license. Preserve the original planning files locally and use copies in `docs/agents` as the contributor references. No live link or receipts until verified.
- Use Corepack directly to select the workspace version of pnpm. This leaves existing global tool shims intact. Node 24 satisfies Smart Account Kit's higher minimum. Resolve the Python stack through uv and commit both lockfiles.
- Keep one Python schema source in the engine. A FastAPI mock imports the same validators so simulated events are checked before delivery. Generate declarations and reject drift in CI.
- Use a temporary platform monitor until the UI agent supplies the production interface. Keep the mode persistent. Prefer a hosted synthetic mock when authorized for deployment to avoid sending personal signals to a server.
- Preserve privacy over the proposed live waveform feed. Only mock mode can send synthetic frames. Playback may send summary power and flatline indicators. The WebSocket never exposes personal recordings or an authentication score oracle.

## 2026-12-16 · Research and publication

- The owner requested private development under 10xAlien. Keep agency and UI briefs in the private repository. Reconfirm visibility before public release. The official event tabs still require verification, as recorded in R11.
- R1–R3 support an independent CAP-87 verifier on SDK 30 and OpenZeppelin revision a3725b8. The published 0.8 tag depends on SDK 28. Explicitly enforce signer membership and operation shape in addition to contract address. Use a dedicated heartbeat route for an installed spending rule.
- R4 and R7 select PyCA cryptography for in-process signing, authenticated wrapping and backups. Galois is a variable-time research decoder. Do not treat recovery or reissue as a production guarantee.
- R5–R9 favor verified public PhysioNet baselines, in-process playback and disjoint calibration and evaluation subjects. Defer live LSL, recordings and personal-data handling. Do not ship a score oracle or use a research-only foundation model for authentication.
- R10 sets the design handoff. Keep the platform viewer disposable. Show uncertainty, provenance and proxy channel labels whenever a source is replayed.

## 2026-12-16 · Account scope

- For the first testnet account, install two immutable OpenZeppelin rules. Permit a heartbeat for the everyday rule and positive transfers of one pinned Stellar Asset Contract within the cap. The full management API would create new authorization routes before the independent admin factors and timelock exist. Omit it from this version. A lost key can strand assets.
- Use disposable keys and the public testnet only. Share the three deployed verifier and policy instances. Instantiate a fresh account per integration test. Verify the deployed code on rerun. A regular demo never starts a transaction or asks the user to provide secrets.
- The public cross-condition baseline is too inaccurate for an authentication decision. Separate signal playback from a synthetic vault integration check. Report any receipt with the provenance of its signer.

## 2026-12-17 · EEG verification and evidence

- Keep the compact learned linear encoder for public replay. It outperformed the fixed baseline and EEGNet on held-out same-visit EER. A different cap and month-apart visits caused a large drop. Report both conditions, retain failed enrollments in recovery accounting, and keep the follow-up whitening model in offline research.
- Use fixed public R01, R02 and R03 inputs for enrollment, verification and simulated responses. Reuse no verification block for two approved requests. Exercise real BCH recovery and ML-DSA, with a fresh random signing seed and device factor per run. Deriving a key from these data would be unsafe.
- Separate local hardware proof from public testnet replay. The named inlet requires consent and metadata. No live transaction route or personal persistence is enabled. The browser can observe the fixed local trial result only.
- Limit the public proof to one heartbeat and a one-test-XLM return payment. Reconstruct both digests independently with the pinned Python SDK. Preserve every ledger outcome, including failed controls and faucet funding. The partial run's signer input was unavailable, so only independently established facts about that run are recorded.

## 2026-12-17 · Returning after a month

- Keep the new [cross-day work](../ml/CROSSDAY.md) in offline replay. A valid signature after a month is evidence of key recovery. A public recording cannot establish the presence of its owner.
- Use separate day-one sessions and fixed, non-overlapping minutes of open and closed rest. Keep the lab-cap result separate from the four positions. Preserve every failed enrollment, all other-person attempts and the range from all credential draws.
- Test a calibrated cutoff sealed into the helper. Discard enrollment embeddings before loading later readings. Restore the final signer through the ML-KEM backup path and verify against the original commitment. Keep the legacy profile as the default for the existing signing flows.
- The joint model recovered more genuine readings and also accepted wrong people. Doubling the probe duration gave no clear gain. Freeze the current results and seek independent validation before selecting a deployment threshold. The helper retains sensitive information, and classifier and decoder share signals.

## 2026-12-17 · Independent returns and a shorter decision

- Freeze [the four-visit results](../ml/LONGTERM.md), including the failed transfer across sites. Use that first external group only for subsequent development. Calibrate with leave-two-out pairs before exposing the [13 reserved people](../ml/HOLDOUT.md). Exact dates are incomplete. Keep the two cohorts separate in code, metrics and documentation.
- Retain the [joint model](../ml/JOINT.md) as a reference. Test a [phase and spectral shape encoder](../ml/PHASE.md) on the same enrollment and quality rules. Recalibrate the new statistic on participants 33–44. Use the new model only in named research commands. It increased genuine recoveries while still accepting other participants.
- A second 120-second reading cannot fit the account's 90-second window. Keep the original proof as a ledger check. Add a [sequential experiment](PROOF.md#a-fresh-reading-inside-the-window) with a verified heartbeat acknowledgment before loading a disjoint 40-second reading. Keep the cutoff unchanged and count missing signatures. Preserve separate [all-pairs evidence](../ml/PACED.md) even when the first step fails. This costs genuine recoveries and still relies on replay timing.
- Keep local public-replay storage optional and isolated. Use a separate device store, reserve attempts before decoding, require the enrolled commitment and refuse damaged or rolled-back files. Use a memory store in tests. No personal recordings or native Keychain access are required.

## 2026-12-17 · Account boundaries and reproducibility

- Leave the public V1 contracts unchanged. Exercise merchant and daily limits, approval escalation and delayed signer replacement in [guarded V2](../contracts/noha-guarded/README.md) with private local ledgers. Use a dedicated agent and guardian plus an ES256 owner. The test origin and disposable virtual authenticator make browser verification reproducible. Public deployment would require independent provisioning, a trusted review surface and control of the relying-party origin.
- Use separate ledgers for the exact same payment at two sides of the time boundary. Leave funds and budget available for a second payment so the replay check has an independent interpretation. Keep [local call journals](LOCAL_TRANSACTIONS.md) separate from [ledger transactions](TRANSACTIONS.md).
- Archive only public wallet envelope XDR from reviewed transaction hashes so invocation and signature checks remain possible when testnet history expires. Continue to require independent ledger queries for execution status and fees.
- Treat historical evidence as read-only. The replay stream can return pinned checks and external aggregate counts. Keep current trial outcomes, public ledger history and negative controls distinct. Browser input cannot choose a signing message or initiate a payment.

## 2026-12-17 · Build verification

- Replace the three older floating action versions with [pinned Node 24 actions](research/R11-compliance.md#reproducible-checks). Keep automatic package caches disabled for this build. A clean runner checks the locked dependencies, archived signed requests, browser controls and local Wasm without payment credentials or personal recordings.

## 2026-12-17 · Interface design

- Replace the brief's aurora, neural gradient and iridescent badge with one light per presence state behind near-black, edge-lit panels, and make the primary action a white pill. The owner rejected gradients and glow as generic.
- Use Solar Line Duotone icons in a single colour. Their CC BY 4.0 licence requires a credit in the app. Every state carries a word and an icon, so colour never works alone.
- Keep liquid glass to controls, with a CSS fallback. Panels stay near-black, which keeps text readable over the light and the blur within three layers.
- Show the mode in one chip per screen, because the owner asked for fewer disclaimers. Request 001 still asks for visible simulation and proxy labels, so the [handoff guide](design/HANDOFF.md#9-open-questions-and-known-gaps) follows it until the owner decides.
- Show only documented numbers, with their sources, on Transparency and the marketing site. The marketing call to action is "Get started", with a custom video player.
- Set نُهى in Readex Pro. Phone screens use compact variants rather than scaled desktop components.
