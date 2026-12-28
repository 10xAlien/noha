# Decisions

## 2026-12-16 · Foundation

- License the code under Apache-2.0.
- Use Corepack directly to select the workspace version of pnpm. This leaves existing global tool shims intact. Node 24 satisfies Smart Account Kit's higher minimum. Resolve the Python stack through uv and commit both lockfiles.
- Keep one Python schema source in the engine. A FastAPI mock imports the same validators so simulated events are checked before delivery. Generate declarations and reject drift in CI.

- Preserve privacy over the proposed live waveform feed. Only mock mode can send synthetic frames. Playback may send summary power and flatline indicators. The WebSocket never exposes personal recordings or an authentication score oracle.

## 2026-12-16 · Research and publication

- Use an independent CAP-87 verifier on SDK 30 and OpenZeppelin revision a3725b8. The published 0.8 tag depends on SDK 28. Explicitly enforce signer membership and operation shape in addition to contract address. Use a dedicated heartbeat route for an installed spending rule.
- R4 and R7 select PyCA cryptography for in-process signing, authenticated wrapping and backups. Galois is a variable-time research decoder. Do not treat recovery or reissue as a production guarantee.
- R5–R9 favor verified public PhysioNet baselines, in-process playback and disjoint calibration and evaluation subjects. Defer live LSL, recordings and personal-data handling. Do not ship a score oracle or use a research-only foundation model for authentication.

## 2026-12-16 · Account scope

- For the first testnet account, install two immutable OpenZeppelin rules. Permit a heartbeat for the everyday rule and positive transfers of one pinned Stellar Asset Contract within the cap. The full management API would create new authorization routes before the independent admin factors and timelock exist. Omit it from this version. A lost key can strand assets.
- Use disposable keys and the public testnet only. Share the three deployed verifier and policy instances. Instantiate a fresh account per integration test. Verify the deployed code on rerun. A regular demo never starts a transaction or asks the user to provide secrets.
- The public cross-condition baseline is too inaccurate for an authentication decision. Separate signal playback from a synthetic vault integration check. Report any receipt with the provenance of its signer.

## 2026-12-17 · EEG verification and evidence

- Keep the compact learned linear encoder for public replay. It outperformed the fixed baseline and EEGNet on held-out same-visit EER. A different cap and month-apart visits caused a large drop. Report both conditions, retain failed enrollments in recovery accounting, and keep the follow-up whitening model in offline research.
- Use fixed public R01, R02 and R03 inputs for enrollment, verification and simulated responses. Reuse no verification block for two approved requests. Exercise real BCH recovery and ML-DSA, with a fresh random signing seed and device factor per run. Deriving a key from these data would be unsafe.
- Separate local hardware proof from public testnet replay. The named inlet requires consent and metadata. Live requests stay on the Mac. The first release held enrollment in memory. A later opt-in mode stores an encrypted credential for the next session.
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

- Replace the three older floating action versions with [pinned Node 24 actions](../.github/workflows/check.yml). Keep automatic package caches disabled for this build. A clean runner checks the locked dependencies, archived signed requests, browser controls and local Wasm without payment credentials or personal recordings.

## 2026-12-17 · Interface design

- Use one light per presence state behind edge-lit panels. A white pill identifies the primary action.
- Use Solar Line Duotone icons in a single colour. Their CC BY 4.0 licence requires a credit in the app. Every state carries a word and an icon, so colour never works alone.
- Keep liquid glass to controls, with a CSS fallback. Panels stay near-black, which keeps text readable over the light and the blur within three layers.
- Show only documented numbers, with their sources, on Transparency and the marketing site. The marketing call to action is "Get started", with a custom video player.
- Set نُهى in Readex Pro. Phone screens use compact variants rather than scaled desktop components.

## 2026-12-17 · UI ownership

Codex now owns the UI implementation alongside the platform. The [design handoff](design/HANDOFF.md) and [shared tokens](../packages/ui/tokens.css) define the screens. Protocol events and verified receipts determine the values and claims in the running app.

- Keep LIVE, REPLAYED and MOCK distinct. The mode chip expands to show source details. Mark simulated steps and proxy contacts in context.
- Model Awake, Drowsy and Asleep as explicit mock controls. Drowsy and Asleep stop approval and discard pending payment intents. Returning to Awake requires a fresh presence check. Mock mode receives no personal EEG. The separate [live console](LIVE.md) runs a local wake classifier after consent.
- Use the handoff’s CSS glass recipes and local font assets. The browser draws synthetic EEG samples on canvas. Recovery rehearsal uses disposable mock metadata.
- Keep internal planning, briefs and competitive analysis outside the repository. Retain technical evidence and setup instructions.

## 2026-12-17 · Interactive cross-day wallet

- The first release used one pinned joint model and the original calibration for the selected OpenNeuro example and [local two-visit import](RECORDINGS.md). The browser sends a recording selection. Only the engine handles samples, recovered secrets or device factors.
- Enroll on two first-day sessions. A different visit must unlock the same signer. Require another return reading for each payment within a 90-second window. Replaying a file demonstrates recovery across visits and provides no proof of a live wearer.
- Keep the local wallet separate from Stellar. Sign structured local instructions with a fresh nonce. Report each debit after verifying its signature against the original commitment. Expose downloadable receipts and [Markdown journals](REPLAY_TRANSACTIONS.md).
- Start with an in-memory account. Opt in to encrypted snapshots protected by the macOS Keychain for restarts. The default process retains its local backup only while running.
- Allow an unlocked owner to register a localhost passkey. When registered, payments above 100 XLM require user verification over the same instruction digest as the ML-DSA signature. Test with an isolated virtual authenticator.

## 2026-12-17 · Guided setup and browser payments

- New credentials use [mixed spectral projections](../ml/COHERENCE.md) with the original quality rules. Restore and reissue use the profile sealed at enrollment. The earlier joint model remains available to existing vaults. Each credential uses exactly one encoder.
- Preview quality on day one before enrollment. Recover the same signer from the backup, then unlock with a separate visit. Keep the optional local passkey step available after unlock.
- Keep the disposable [Stellar testnet flow](INTENT.md#browser-approval) separate from the simulated balance. The user first reviews deployment and funding. The second review authorizes only a heartbeat followed by a one-XLM return to that payer. Use a private SDK process, fixed contract addresses and independent digest reconstruction.
- Record each network submission in Markdown before sending it. Publish only signed public envelopes and ledger metadata from the disposable public demo. Keep imported recordings and persistent vaults local unless the operator explicitly enables testnet.
- Use paired loopback ports for parallel local sessions. Each engine permits only its own browser origins. Passkeys use the corresponding localhost port.

## 2026-12-17 · Cross-day enrollment and independent validation

- Use [Weighted](../ml/WEIGHTED.md) for public enrollment. Double the first-day signal to eight minutes and leave each return check at one minute per eye condition. Preserve the original chance to fail on each of five non-overlapping readings. A probe supplies no participant label, earlier score or additional retry.
- Keep the existing mixed and joint vaults on their authenticated profile. New imported FCz cap files use the stricter external cutoff of 1.35. Both formats use the same Margin return embedding. Two longer enrollment sessions use Extended pooling, which passed both return readings for 18/24 owners in the reserved Dortmund group, compared with 14/24 for Weighted.
- Keep the public comparison group separate from the [external study](../ml/INDEPENDENT.md). Freeze the site cutoff on 16 development participants, report both 24-person groups, and count unusable attempts. Preserve the failed home Muse 2 transfer results. The browser offers no live headset payment path.
- Preserve high DC offsets only on explicit import request. Never interpolate a rejected interval or relax the per-interval gate. Verify all temporary CSV outputs through the wallet and retain [local receipts and refusals](IMPORTED_TRIAL.md) without participant names or raw EEG.

## 2026-12-17 · Public Muse 2 replay

- Use a separate, explicit `NOHA_MUSE=1` instance for HEROIC recordings. Keep the existing cap profiles, private import format and live inlet independent. Isolate saved vaults by source. Public Muse replay defaults to local signing. Set `NOHA_TESTNET=1` for the separate, reviewed Stellar testnet flow.
- Fit the shared [headband encoder](../ml/MUSE.md) on visits 2 and 3. Issue the helper from visit 2 alone. Keep the two-day enrollment comparison in the evaluation tools. Both profiles recognized six people at least once.
- Use participant 5 as a reproducible example of a fourth visit, backup restore and fifth visit. All 12 remain selectable. The encoder receives native voltages. The selector supplies no identity to the signing gate.
- Require the spectral support checks for every headband probe. The [independent controls](../data/AHN.md) demonstrated that normalization could amplify weak out-of-cohort responses. Keep the original results available for comparison. Report how many recordings reached key recovery and include early refusals in all denominators.

## 2026-12-17 · Cross-day Muse signatures

- The original paired release issued public Muse replay credentials with [v3](../ml/models/muse-v3.json). Downweight unstable spectral coefficients and check agreement across development days and spectral scales. The helper uses the sealed 1.70 cutoff. Keep existing 1.55 credentials on their original guarded encoder and fixed acquisition through restart, restore and device reissue. Reject unknown profiles before loading EEG.
- Select both disjoint readings before verification. If either fixed set has fewer than 12 clean epochs, reacquire the pair at half-second offsets with the original signal checks. Never retry a refused credential under a second model.
- Compare repeated recordings explicitly. Visit 2 alone supplies each credential. The shared fit uses visits 2 and 3 of these same 12 wearers. Visits 4 and 5 informed model selection in this revision. Report observed signatures on these dates alongside wearer omission and cross-study rejection, including the counts reaching key recovery.

## 2026-12-17 · Wearable approval, account controls and hosting

- Use v3.1 for new Muse vaults. It requires consistent evidence across 36 clean epochs and retains eight successful owners. The optional v4 one-date profile verified two owners. Record full challenges, shorter clips and every early refusal.
- Keep the wearable credential profile with the sealed helper. A restored credential selects its original encoder and threshold. A failed match never tries a different model.
- Keep live headset input on its own loopback service. Polling transmits contact and approval status. A separate, bounded local proof checks the final consent action. Testnet deployment and payment remain deliberate replay actions.
- Use separate approvals for the testnet deposit and payment. Pin the amount and classic recipient in both. Deploy Guarded V2 separately with disposable software factors to verify budgets and revocation.
- Use a browser-only mock for the hosted demo. The static export includes the marketing pages and simulated walkthrough. It opens no engine connection. The private GitHub repository and local signing engine remain separate.
- Keep portable backup and deletion under Security. Archive import requires an empty vault. Local agent revocation cancels queued requests. On-chain revocation uses the owner and guardian.
- Use an underline for focus on editable controls and retain keyboard focus rings on navigation and buttons.

## 2026-12-17 · Local Authentication and one-date Muse v4.1

- Keep previews on loopback. `make muse-local` requires the cached HEROIC archive and disables Stellar. Publishing the website requires separate owner authorization.
- Show Authentication on the landing page and in desktop and mobile navigation. Route both the new URL and existing onboarding links through the same enrollment flow. Read the active signer and unlock expiry from the local engine. Require a new challenge after restore.
- Use [v4.1](../ml/MUSE_V4_1.md) for new single-date Muse credentials. The authenticated cutoff selects the original acquisition and model for existing vaults. Prepare public Visit 2 calibration in memory during setup without issuing a credential. Keep paired v3.1 and historical v4 benchmarks separate. Include short readings in the denominator and fail the evaluation on a verified other-person signature.
- Report same-day Muse tests separately from cross-day cap studies. A different cohort has its own first-day calibration. The [independent evaluation](../ml/MUSE_INDEPENDENT.md) keeps the decision rule fixed across sites.
- Render all four Mindprint contours independently. Their idle motion is decorative. Only an engine result can change the approval state. Pause rendering offscreen, in hidden tabs and when the user requests reduced motion.

## 2026-12-17 · Single-date Muse v4.2

- Use [v4.2](../ml/MUSE_V4_2.md) for new one-date Muse credentials. The signed profile selects the original encoder on restore. Keep the 24-epoch minimum, two disjoint readings, device binding and verified ML-DSA challenges.
- Measure at least one successful return, every available return and two distinct successful return dates separately. Treat HEROIC as development data. Count every wearer on [UNIVERSE](../ml/WEARABLE_DATES.md), including first-day signal failures. Keep chronological and alternating readings separate.
- Fetch only checksum-pinned public recording ranges on explicit request. Keep raw captures, fits and personal vaults outside the repository. The local browser flow runs on loopback with testnet disabled.

## 2026-12-17 · Wearable verification and local storage

- Keep v5 behind the offline launcher. The sealed cutoff selects the original model after restoration. Public EEG arrays are read-only, bounded to Visit 2 and one return pair per engine. Every attempt recomputes the response and verifies its own signature.
- Separate the [cohort replay](../ml/MUSE_V5.md) from one-person research. The latter produced a wrong-person signature in each UNIVERSE setting. Requiring three matching views blocked those signatures but left no complete owner visits. Neither one-person experiment can authorize an app request.
- Default to volatile live sessions. Encrypted Mac storage requires an operator-configured directory and explicit wearer consent. Require fresh contact, wakefulness and a verified challenge after reopening. A temporary reference may veto the next review only. It cannot update enrollment or bypass the original gate. Synthetic inlet validation and [live evidence](LIVE_V5_TESTS.md) remain separate from replay results.

## 2026-12-17 · Muse S v6

- Keep the UNIVERSE replay on its own sealed profile. Accept only the fixed recordings and use a distinct credential cutoff of 1.97. The replay engine enforces Field A for unlocking and Field B for signing. The browser receives the active roster and recording names. Measured examples guide selection and have no role in authentication.
- Fit the field and lab cohorts separately on Lab 1. Report people held out of v6 development separately and count short readings as refusals. The observed errors with a missing wearer rule out live use of this group classifier.
- Run the offline headset preflight before connecting. Display contact history from received observations, leaving gaps blank. Reject cumulative clock drift and samples reused across prompts. Hardware validation remains open.

## 2026-12-17 · Paired wallet, Muse S v7 and wake checks

- Default the [local wallet](UNIFIED_WALLET.md) to one-wearer Muse S enrollment. Restrict v7 to pinned UNIVERSE replay. Return challenges are disjoint chronological halves. A different date needs a new unlock. Report cross-device false matches alongside the [development results](metrics.md).
- Use a launch secret, separate consent for LSL and independent credentials for replay and the headset. Preserve pairing and Guarded requirements on backup restore. Keep the heartbeat and transfer checks in compiled Stellar contracts on isolated local ledgers.
- Keep the trained wake threshold. Recheck every half second during prompts and confirmation. The more permissive rolling rule remains a measured experiment. Headset approvals bind the reviewed recipient, amount, signer and nonce. Explicit confirmation consumes the proof once.

## 2026-12-17 · Reproducible demo

- Use the project archive for the two briefs removed in commit 094986a and the supplied requirements plus [wake evidence](../ml/AWAKE.md) for the missing awake-to-sign addendum.
- Reuse the existing one-file HEROIC replay and participant 5 for the Docker wallet. Label simulated cues and wake inputs and keep the measured Athena gate native.
- Cover all ten named Attack Lab controls in the handoff, which also specifies six display states.
- Keep the website local. The static walkthrough replays public EEG summaries and archived receipts without opening a signing session.
- Keep each Attack Lab transaction on a separate disposable account. For local refusals the receipt proves the transfer lacked owner authorization. Only confirmed ledger outcomes count as on-chain results.
- Run network-writing browser checks separately with `make test-demo`. The ordinary suite enables additional offline recording checks when their local caches exist.
- Keep the static export on localhost with a Netlify configuration. Link the Docker path from the README because the public domain did not resolve.
- Identify the Friendbot availability probe as Noha and retry interrupted recording downloads up to three times. Preserve one submission per transaction and fall back to MOCK after the original timeout.

## 2026-12-18 · Continuous integration

- Build the Docker image and run its smoke test on a separate runner. Sharing the Rust runner exhausted its disk while compiling the release contracts.
- Use a temporary roster and dated synthetic visits for offline Muse unit tests. Exercise the checksum-verified recordings in integration tests and the Docker walkthrough.

## 2026-12-18 · Public testnet wallet

- Ship one static browser wallet for Vercel and Docker, retaining the engine console for native research and explicit mock sessions.
- Match disjoint HEROIC readings from selected successful returns and replay a separate BOAS wake sequence. Public replay cannot demonstrate the wearer's presence.
- Keep the non-extractable device key in IndexedDB and mirror only ciphertext to a per-browser Docker volume entry. Use the backup and separate recovery code on another device.
- Use Guarded V2 with a daily agent allowance set at creation and a dedicated helper as merchant and fee payer. Set owner limits above the native asset supply so the available balance bounds user payments.
- Renew presence on demand before each reviewed payment. Idle tabs and stale-heartbeat controls must not spend fees or renew presence in the background.
- Treat the recorded signal, software admin factors and simulated fee-payer compromise as demonstrations. Confirm ledger inclusion separately from local controls.
- Use the stable Vercel production address in the walkthrough and keep the video link on its placeholder until a recording is available.
- Link both browser runs to Stellar Expert and describe the local decision behind each submitted refusal so judges can distinguish the evidence.
- Mark the educational headset toggles as MOCK and keep their two-minute research film separate from the upcoming wallet demo video.

## 2026-12-18 · Neural Glass pass

- Change only presentation in the wallet, console and demo. Keep every label, control, test hook and handler; where a design would need new state, get as close as styling allows.
- Show wallet toasts at the bottom right of the dashboard and at the top right of the access card, so they never cover a control the walkthrough uses.
- Load three.js only on the landing, after the page is idle, and skip it for reduced motion or a software GPU. A static poster takes its place and the headline renders first.
- Replay the 2,420 bytes of a real ML-DSA-44 signature from journal entry 13 on the landing. Label the wake-state and signal shapes as illustrations, never as readings.
- Use secondary rather than tertiary text for the ledger label in the wallet header. It sits on the blue wash, where tertiary text falls below 4.5:1.

## 2026-12-18 · Website, second pass

- Lead the website with the brain-signal unlock. Mention post-quantum signatures in one landing section and as facts on the technical pages, not in the hero, the header or the metadata.
- Keep the header to the logo, five pages and Get started. Move Authentication to the footer, where the local builds still link it, and drop the testnet badge from the header. The footer and the closing section keep the testnet notice.
- Remove the Arabic name from the logo, onboarding, footer and About page.
- Draw the website's icons from Phosphor (MIT) in `public/ui/icons/site`. The wallet and console keep Solar.
- Hold each landing chapter on screen while the particle field morphs, then stack the sections so each one covers the last. Both stay in plain document flow for reduced motion.
- Play the signature replay on its own when it scrolls into view. It never signs anything.
- Keep the demo video notice in the README only.

## 2026-12-21 · Website, signal pass

- Rebuild the website around the line The signal is the key. The landing pairs a still particle mind with four running EEG channels, and each page head runs one channel. Three.js keeps its guards: it loads after idle and never for reduced motion or a software GPU, and the poster paints first.
- Scope the night, paper and volt palette and Readex Pro's width axis to the website. The wallet, console and demo keep Neural Glass.
- Keep the header to the wordmark, a Testnet badge, How it works, Security and Get started. This replaces the header rule of the second pass. Every page stays in the footer, and Authentication stays local-only.
- Size the hero word and the footer wordmark with container query units rather than script.
- Give each website page its own 1,200 × 630 share card. `node scripts/og.mjs` draws them from the page's headline and channel; set `NOHA_BROWSER=chrome` to use the installed Chrome. Cards, canonical links, the README and the guides use noha.network at the owner's direction. The 18 December receipts still name the Vercel address their run used.
- Name illustrated screens and prints as illustrations in their accessible labels. The visible captions were dropped at the owner's request.
- Darken the header glass so its labels keep 4.5:1 contrast over the light sections.
- Send the bare root of noha.network to the website with a temporary redirect, and www.noha.network to noha.network. The same export keeps the wallet at / for noha-stellar.vercel.app and the local demo, and Vercel serves files before rewrites, so only a redirect can take the root. The redirect leaves `?view=` and `?network=` alone, and links into the wallet always name a view.
- Add an ear beat after Read as a stage of the particle field. The four traces wind into an ear in order along their length, so each reads as one thread drawn into it: the forehead channels draw the ear, TP9 the earbud and TP10 the signal it sends out. The ear lets go signal first, so the signal carries on into the lattice. The beat keeps the others' rhythm, and reduced motion keeps the poster as it does for every beat. Its proof links Apple's patent application US 2023/0225659 A1, and a note says it is an application, not a shipped product or a partnership, and that Noha has not been tested with ear-worn sensors.

## 2026-12-25 · Dependable testnet transactions

- Take the footprint, restore list and resource fee from a simulation that runs just before signing. Add 20%, which the ledger refunds if unused, and bid twice the recent p90 inclusion fee. A fixed ceiling of 1 XLM had stopped every new wallet once testnet archived the shared verifier and Wasm. The ceiling is now 50 test XLM and only stops a broken estimate.
- Simulate again and retry once when Stellar calls the fee, resources or sequence number outdated. After a lost response, repeat only the identical signed transaction.
- Let one helper account send one transaction at a time, across tabs.
- After a testnet reset, deploy the verifier from the committed Wasm under the wallet's own helper and create the wallet again at the same address. Clear the old receipts, because their ledger no longer exists.
- Restore and extend the published contracts instead of redeploying them, so every published ID and receipt stays valid. A daily workflow does this without secrets.
- Count an Attack Lab control as blocked only when the contract itself rejects the call.

## 2026-12-26 · One shell from the landing page to the wallet

- Rebuild the browser wallet and the landing hero from the owner's redesign export, on top of the existing vault, chain and history code. This replaces Neural Glass in the wallet. The native console and `/demo` keep it.
- Mount one shell in the root layout, above the routes. Its canvas, sidebar, number and main button never unmount, so the brain on the landing page turns into the one in the wallet and the balance stays put between screens.
- Let every step wait at fixed points for the vault or the ledger. Motion cannot announce a result before it exists, and a failure stops the step where it happened.
- Give the interface one typed contract to the wallet. The export's pretend wallet, sample activity and guessed limits are not shipped. Participants, visits, fees, balances and receipts come from the replay manifest, the account and RPC.
- Put the wallet's disclaimers on Transparency, which also opens from the Testnet mark on the landing page and during sign-in. Errors, the full address before signing and the warnings before erasing or revoking stay where they are needed.
- Label the rings and traces on that page as drawn for each participant and visit. They are not readings.
- Keep the landing links on phones, although the export hides them there, and keep the sections under the hero.
- Keep one brain on the landing page and let the scroll pour it into the four waves that the story goes on with. The shell draws this on its own canvas, so it needs no WebGL. The particle field takes over on the same curves and the same clock. For reduced motion the brain leaves with the hero and the waves stand still.
- Run the recording at sign-in from the left edge of the window into the brain. The export starts it beside the words on wide windows. Here tall words lift the brain instead, and only the lowest windows keep the short waves.
- Hold the signal still for reduced motion and change screens at once.
- Drive the built wallet in Chrome under its production headers and an in-memory testnet that checks authorizations as the contract does. CI covers payments, the agent, all ten refusals and restore without touching testnet.
- Draw the QR code from `uqr` modules in place of `qrcode.react`, because the signal's points form it.
- One button holds every step, so a second press can meet the next one. Accept a press that cannot be undone only after its label has stood for 0.7 seconds, and count a held Enter once. Ask before every erase and revocation, also after a failure.
- Let signing out end a running attack. What has already left the browser can still reach a ledger. Nothing more is signed or sent, and the next session starts at once.
- Settle a confirmed step within five seconds even when no read succeeds, and mark the old numbers as delayed. Take a revocation and a renewed heartbeat from their receipts. Never count a heartbeat that Stellar refused.
- Offer only addresses that the wallet has paid as recent recipients. Anyone can send dust from an address that looks like a known one.
- Set a long amount smaller instead of rounding it or cutting it off.
- Keep the amount and the recipient of a failed payment on screen, because the button offers the same payment again. Give an error code one line, and link the ID of a transaction that Stellar has not confirmed.

## 2026-12-27 · One video, and who Noha is for

- Use one 45-second YouTube video as the trailer and the demo video, at the owner's direction. The README says that it shows sample data, because its accounts and balances are not on the ledger. The website links neither.
- Keep every README badge in the repository. On December 27 shields.io stopped answering, and GitHub showed broken images at the top of the README.
- Open the README with the owner's positioning: brain-computer interfaces will become everyday devices, and Noha is a wallet for them that already works on testnet.
- Say in the README that Noha is for the first people to wear a brain-computer interface every day. The hackathon asks who a project is for. The owner chose this answer because it follows from the opening.

## 2026-12-28 · Say what the replay shows

- Name the source of the wake check beside the balance. The recording comes from BOAS participant 8, a different person from the selected HEROIC participant, so the wallet no longer says that anyone is awake.
- Tie the heartbeat and the four checks to owner payments. The agent pays one merchant within its daily limit without a heartbeat, and the wallet, the website and the tour now say so.
- Say that the signing key is random and that anyone using the same browser can replay the unlock. The website no longer says that minds can’t be copied.
- Show the headband results beside the lab-cap results, and say that the lab-cap attempts come from the same 16 people.

## 2026-12-28 · Evidence a reader can check

- Rebuild the seven contracts in CI and compare them with the release checksums. A runner on Linux and a Mac produce the same bytes. The README links to the runs on main and claims no status of its own.
- Keep no exceptions for the secret scanner. The [security guide](SECURITY.md#secret-scan) names each flagged file and shows how to check it.
- Name what the wallet uses today apart from what is archived. The README lists one dated account with the code that RPC returned for it. The V1 contracts keep their evidence in a section of their own.
- Say that Docker serves a static wallet and deploys nothing. Your browser creates the account.
- Ship the Phosphor licence beside the website icons, so both static builds carry it. The text is the project's own.
- Let a row in **History** open to its full hash, ledger and result, because the explorer can lag behind. A row exists only after a ledger has answered, and its result is what that ledger said. The wallet never sends a payment again by itself. **Recent activity** stays as short as it was.
- Show recovery as three separate cases: the same browser, another browser and another device. Only the first two were tested.
- Compare the owner with the agent on one account, one recipient and one expired heartbeat. The guide names the helper as the merchant and claims no real shop. It keeps the simulated clock test apart from the testnet run.
- `make verify-browser-replay` rebuilds the shipped replay in a temporary folder and compares it with the app's copy. It never downloads and never writes to the app. A missing recording is reported as not checked, which is not a pass.
- Keep the text for the Build page in [submission.md](submission.md). It names what is replayed in its second paragraph, dates its receipts and lists every simulated part in one table. The owner pastes it by hand.
- Use one video as the trailer and the demo, and say so next to the link. One of its screens still says **Four checks on every payment**, so the README and the Build text correct that.

## 2026-12-28 · A shorter way to a real payment

- Start the README with a payment that needs one browser profile. The recipient is the wallet's own helper, copied from **Agent guardrails**. It shows a heartbeat and a transfer, and the page says that it is not a deposit from outside. The route between two wallets stays right below it.
- Say near the top that the recordings are public replays which anyone with the browser profile can use. A reader needs that before the first step.
- Give start-up times as one dated run with its cache state. They depend on the computer, the network and testnet, so the README promises none.
