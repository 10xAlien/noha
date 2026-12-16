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
