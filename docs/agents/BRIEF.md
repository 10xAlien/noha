# NOHA: brain-unlocked, quantum-safe smart accounts on Stellar

> **Name:** Noha (نُهى), Arabic for "mind" or "intellect". **Domain:** noha.network.
> **What this file is:** the master build brief for the coding agents working on this repo.
> **Who reads it:** Codex (platform agent) reads all of it. Claude Code (UI agent) reads `docs/agents/UI_BRIEF.md` instead, to save tokens.
> **Target:** Stellar Hacks: Full Orbit (DoraHacks), an open-ended hackathon judged on a working product running on Stellar.

---

## Table of contents

0. How to use this brief
1. The pitch
2. The problem
3. The solution: eight pillars
4. Why now
5. Honest constraints (read before designing anything)
6. Architecture
7. Threat model and Attack Lab
8. Tech stack
9. Repository layout
10. Phases and acceptance criteria
11. Demo and judge path
12. Engineering standards
13. Two-agent collaboration protocol
14. Git and commit rules
15. Judging map and win checklist
16. Open decisions for the owner
17. References

Appendices: A. Protocol v0 · B. AGENTS.md template · C. Claude Code setup files · D. commit-msg hook · E. Worktree commands · F. Glossary

---

## 0. How to use this brief

### 0.1 Who does what

| Role | Owns | Reads |
|---|---|---|
| **Codex** (platform agent) | Research, Soroban contracts, cryptography, neural engine, protocol/API, SDK, the web app's data layer, mock server, ML training and evaluation, tests, CI, docs, integration and merges into `main` | This whole file |
| **Claude Code** (UI agent) | Figma design through the Figma MCP, design system, every visual part of the web app (pages, components, styles, motion) | `docs/agents/UI_BRIEF.md`, `docs/research/ui-direction.md`, `packages/protocol` types. Not this file. |
| **Owner** (human) | Every decision marked **OWNER**, headset sessions, secrets, consent from people who get recorded, the final DoraHacks submission | Everything |

### 0.2 Operating rules for every agent

1. **Research first.** Phase 1 comes before code that depends on it. Never trust memory for versions, APIs or prices: verify, then record the source in `docs/research/`.
2. **Decide, then record.** Make reversible decisions yourself and log them in `docs/DECISIONS.md` (context, choice, alternatives, consequences). Ask the owner only for credentials, spending real money, mainnet deployment, naming and branding, anything irreversible, or a real conflict inside this brief.
3. **Never fabricate.** Every number that appears in the README, the UI or the pitch must come from a script in this repo that anyone can rerun. Label anything simulated, replayed or mocked wherever it appears.
4. **Keep `main` demoable.** `make demo` must work at every commit on `main`.
5. **Stay inside your ownership boundaries** (section 13). Ask the other agent through `docs/agents/REQUESTS.md`.
6. **Keep `docs/PROGRESS.md` current**, so any agent or a fresh session can pick up where work stopped.
7. **No secrets in git, ever.** The hackathon rules forbid exposing secrets or private keys. Generate testnet keys at runtime; commit only `.env.example`.
8. **Nothing aimed at the judges.** No hidden text and no instructions to graders or AI evaluators anywhere in the repo. The rules disqualify "hidden or misleading content meant to influence how a submission is evaluated" and "fake or borrowed on-chain evidence". README and AGENTS.md hold facts and run instructions only.
9. **Know the hackathon rules.** Only work done during the submission period is scored, and the repository as it stands at the deadline is what gets judged. Judges clone, build and run the project, check contract IDs or transaction hashes, and count anything they can't confirm as not done. They prefer an honest work-in-progress to a polished mystery.
10. **Be honest in the product itself.** The UI and docs never claim the system is unbreakable, audited or production-ready. Section 5 sets the tone.

### 0.3 Definition of done (any task)

A task is done when its code builds, its tests pass locally (`make check`), its docs are updated, `make demo` still works, and it is committed following section 14.

---

## 1. The pitch

**One-liner:** Noha makes your live brain signal the key to a quantum-safe Stellar account. There's no seed phrase to steal, nothing a deepfake can imitate, and the account locks the moment you take the headset off.

**The name:** Noha (نُهى) is Arabic for "mind" or "intellect", which is exactly what unlocks the account. Use this in the landing page and the pitch.

**Elevator pitch:** Every credential we use today can be copied: passwords are phished, seed phrases are stolen, faces are photographed and deepfaked, fingerprints are lifted off a glass. Even the signatures guarding crypto wallets are on a clock, because a large enough quantum computer breaks the elliptic-curve math behind them. Noha replaces all of that with two things that can't be copied in the same way: the live electrical signature of your brain, read by an everyday EEG headband, and post-quantum ML-DSA signatures, which Stellar smart contracts can verify natively since Protocol 30. Your brain unlocks a quantum-safe key that never leaves your device. A Soroban smart account only accepts signatures from that key, only within limits you set, and only while the chain has recently seen proof that you were present. Take the headset off and spending stops, on your device and on-chain.

---

## 2. The problem

### 2.1 Today's credentials can be copied or forged

- **Seed phrases and private keys** are a single point of failure. They get phished, stolen from cloud backups, or lost.
- **Passwords and one-time codes** fall to phishing kits and SIM swaps.
- **Faces and fingerprints** are public. Your face is in thousands of photos, and you leave fingerprints on everything you touch. Once leaked they can never be changed, and they keep getting spoofed with lifted prints, 3D masks and AI-generated faces injected into camera feeds.
- **Deepfakes** now beat remote identity checks in real time, and voice cloning beats voice authentication.

Incidents to verify and cite in `docs/research/problem.md` (they are widely reported, but cite primary sources before using them in the pitch):
- A 2024 deepfake video call in which an Arup employee in Hong Kong was tricked into transferring about US$25 million to fraudsters posing as the CFO and colleagues.
- The Chaos Computer Club bypassing iPhone Touch ID with a lifted fingerprint (2013), and reconstructing a politician's fingerprint from press photos (2014).
- The 2015 US Office of Personnel Management breach, which exposed about 5.6 million fingerprint records.
- Public warnings in 2025 from technology leaders that AI has defeated voice-print authentication at banks.

### 2.2 One-time checks leave the session open

Face ID and fingerprint readers check you once, at unlock. After that, whoever holds the device holds the session. Nothing proves that the owner is still there when a payment goes out.

### 2.3 The quantum clock

Stellar classic accounts sign with Ed25519, Bitcoin with ECDSA and Schnorr, and Ethereum with ECDSA. All of these are elliptic-curve schemes, which Shor's algorithm breaks on a large enough quantum computer, and public keys sit openly on-chain. "Harvest now, decrypt later" also threatens anything encrypted today. Biometric data is the longest-lived secret there is: you can rotate a key, but you can't rotate your brain. Any system that stores biometric material has to be quantum-safe from day one.

### 2.4 New surfaces, no identity layer

- **Wearables:** smart glasses and earbuds are gaining sensors, and none of them has a native identity layer.
- **AI agents now spend money:** on Stellar, x402 and MPP agent payments are live on mainnet. Agents need bounded autonomy, and large moves need proof that a live human approved them.
- **Value at stake on Stellar is rising fast:** in 2026, tokenized real-world assets grew from about $785 million to more than $5 billion, and monthly payment volume went from $1.8 billion in January to $18.5 billion in October (Full Orbit hackathon page).

---

## 3. The solution: eight pillars

| # | Pillar | What it means | Where it lives |
|---|---|---|---|
| 1 | **Neural Unlock** | An EEG signature, plus a liveness challenge, unlocks a post-quantum signing key held on the device | `services/neuro` |
| 2 | **Quantum-safe smart account** | An OpenZeppelin smart account on Soroban that authorizes spending only with ML-DSA signatures, checked by Stellar's native CAP-87 host functions | `contracts/` |
| 3 | **Presence-bound authorization** | Continuous authentication off-chain, plus an on-chain *Presence Policy*: neural "heartbeats" keep the account's everyday spending rule alive; when they stop, spending stops | `services/neuro`, `contracts/presence-policy` |
| 4 | **Layered policies** | Everyday limits with the neural key alone; high-value moves need the neural key plus a passkey; admin changes need a passkey plus a guardian and a timelock | `contracts/noha-account` |
| 5 | **Agent guardrails** | An AI agent spends within a budget and an allowlist; anything above that needs your live neural co-signature | `contracts/`, `apps/agent-sim` |
| 6 | **Revocable neural credentials** | Cancelable templates: if helper data leaks, reissue an unlinkable new credential, and rotate the on-chain key when needed | `services/neuro/vault` |
| 7 | **Privacy by design** | Raw EEG never leaves the device. Nothing biometric goes on-chain. Backups are encrypted with ML-KEM-768 plus AES-256-GCM | everywhere |
| 8 | **Attack Lab and transparency** | Live, reproducible attacks that fail on screen (impostor, replay, synthetic EEG, forged signature, simulated quantum break of the fee-payer key), plus measured error rates and a "what's real vs replayed" table | `services/attacks`, `ml/`, web |

### 3.1 How unlocking works (default: "gate mode")

1. **Enrollment:** several recordings (eyes-open rest, eyes-closed rest), possibly over several days, go through quality gates and become embeddings, which are averaged into a template.
2. **Cancelable transform:** a secret, per-user random projection turns the template into bits. A new projection key gives a new, unlinkable bit string from the same brain.
3. **Fuzzy commitment:** a BCH error-correcting code locks a random 256-bit secret against those bits. Only helper data is stored (encrypted), never the template.
4. **Key:** a random ML-DSA-44 seed is generated once. It is wrapped with AES-256-GCM under a key derived from the secret with HKDF-SHA3-256 (`info = "noha/wrap/v1"`).
5. **Unlock and sign:** a fresh reading passes the liveness challenge and continuous presence scoring, recovers the secret, unwraps the seed, derives the key pair, signs the authorization digest, then zeroizes key material (best effort).

"Derive mode" (key derived straight from the brain secret) stays available as an experimental flag to demonstrate the idea and its weaknesses. It's never the default.

### 3.2 How presence reaches the chain (the flagship on-chain idea)

- While the engine's presence state is `PRESENT`, it signs a `heartbeat(account)` call to the **Presence Policy** contract every *T* seconds (default 30) with the neural ML-DSA key.
- The policy stores the last heartbeat time per account and per rule, read from `env.ledger().timestamp()`.
- The account's everyday spending rule attaches the Presence Policy. Its `enforce` step rejects any spend if the last heartbeat is older than *W* seconds (default 90).
- The heartbeat calls go through a separate, minimal context rule (neural signer, presence policy not attached), so a stale heartbeat can't deadlock the account.
- The result: even if a neural signature were somehow produced, the chain itself refuses everyday spending unless the owner was recently present. High-value moves still need the passkey.
- Validate this design against OpenZeppelin Stellar Contracts v0.8 in research task R2. If a policy can't do this, record the alternative in `docs/DECISIONS.md`.

---

## 4. Why now

- **Stellar Protocol 30 ("Bell") made post-quantum signatures native.** CAP-87 adds `verify_sig_ml_dsa_44/65/87` host functions (FIPS 204, pure ML-DSA, external interface with a context string). soroban-sdk 30 exposes them as `env.crypto().ml_dsa_44_verify(&public_key, &message, &signature, &context)`, which panics on an invalid signature. They went live on testnet on November 3 and on mainnet on November 23, 2026. Building against them requires Stellar CLI v30.0.1 or later.
- **Nobody ships it to users yet.** DefiLlama's quantum-readiness tracker says no wallet or audited account contract offers ML-DSA yet. The hackathon's own Ideas tab lists "Quantum-safe account" as a prompt, so expect other teams to build plain ML-DSA accounts. Noha's edge is the brain-presence layer on top.
- **Smart accounts became modular.** OpenZeppelin Stellar Contracts v0.8 smart accounts compose context rules, signers and policies, with pluggable verifier contracts. Smart Account Kit (TypeScript) deploys and drives them with passkeys and works with the OpenZeppelin Relayer for fee sponsorship.
- **The SDF is pushing the same direction.** Its Quantum Preparedness Plan names contract accounts as the 2026 route to quantum-safe signing for enterprise wallets.
- **Consumer EEG is shipping.** Muse S Athena (four on-head EEG channels plus auxiliary channels, EEG plus fNIRS), NextSense EEG earbuds, Neurable One headphones with 12-channel EEG in the ear pads, and NAOX earbuds. Yneuro's neural authentication (Neuro ID) was named a CES 2027 Innovation Awards honoree.
- **The EEG tooling matured.** MNE-LSL, OpenMuse (Muse S Athena over LSL), Braindecode, and Meta's Universal Brain Model (December 2026).
- **The quantum migration is underway everywhere.** NIST published FIPS 203, 204 and 205 in August 2024. Ethereum targets quantum-resistant transactions in the first half of 2027. Google estimated in March 2026 that breaking 256-bit elliptic-curve cryptography could take about 1,200 logical qubits.

---

## 5. Honest constraints (read before designing anything)

These shape the product. Put them in the README's "Limitations" section and in the Transparency screen.

1. **EEG biometrics are noisy.** A large 2025 study (345 people, about 6,000 sessions, medical-grade caps) found an equal error rate of about 6.7% one day after enrollment, rising to 14.3% after a year. Keeping only a consumer headset's electrode positions raised it to about 13% (Emotiv), 17% (DSI-VR300) and 18% (Muse 2). A 2026 model got about 24% on one-second, single-session checks with a consumer Emotiv headset, but roughly 2–3% with several enrollment sessions and longer recordings (30 people).
   **Consequence:** the neural factor is a continuous presence factor and key-unlock that sits inside policies (limits, passkey for high value, guardians for recovery). It's never the only defense for large amounts. Longer windows, several enrollment sessions and sequential scoring are core design choices, not extras.
2. **EEG spoofing is hard but not impossible.** Published attacks include hill-climbing synthetic EEG against score oracles and adaptive alterations of stolen recordings.
   **Consequence:** liveness challenges, no raw score oracle, rate limiting, templates that never leave the device, and an Attack Lab that shows these defenses honestly.
3. **Fuzzy extractors leak and brain features carry limited randomness.** Hence gate mode by default, reliable-bit selection, a proper BCH code, encrypted helper data, and measured key-recovery rates for both genuine users and impostors.
4. **The fee payer isn't post-quantum.** Stellar classic accounts, outer transaction envelopes and consensus still use Ed25519. Noha's funds sit in a contract account that only ML-DSA (plus a passkey) can authorize. The Ed25519 fee payer can submit transactions but can't move user funds. The Attack Lab demonstrates exactly this.
5. **Meta's Universal Brain Model:** its weights are CC BY-NC 4.0, and its model card puts "any decision about an individual" out of scope. Use it only as a research benchmark (R6). Never put it in the live authentication path, and never bundle its weights.
6. **Prototype status:** testnet only, unaudited, not for real funds. Say so in the README and in the app footer.

---

## 6. Architecture

### 6.1 Diagram

```mermaid
flowchart LR
  subgraph Device["User device (local)"]
    HS["EEG source<br/>Muse S Athena via OpenMuse (live)<br/>or MNE-LSL Player (replay)"] -->|LSL| ING["Neuro engine<br/>ingest + quality"]
    ING --> EMB["Embedding model<br/>(Braindecode)"]
    EMB --> PRES["Presence state machine<br/>sequential scoring + liveness"]
    PRES --> VAULT["Neural vault<br/>cancelable template + BCH fuzzy commitment<br/>wrapped ML-DSA seed, ML-KEM backup"]
    VAULT --> SIGN["ML-DSA-44 signer"]
    API["Engine API<br/>REST + WebSocket"] --- PRES
    API --- SIGN
    WEB["Web app (Next.js)<br/>UI by Claude, data layer by Codex"] <-->|protocol v0| API
    SDK["@noha/sdk<br/>auth digest, AuthPayload, submit"] --- WEB
    PK["Passkey (WebAuthn)<br/>via Smart Account Kit"] --- SDK
  end
  subgraph Stellar["Stellar testnet (Soroban)"]
    ACC["noha-account<br/>OpenZeppelin smart account v0.8"] --> VER["mldsa-verifier<br/>CAP-87 host functions"]
    ACC --> POL["presence-policy<br/>heartbeat freshness"]
    ACC --> LIM["spending and allowlist policies"]
    ACC --> WA["WebAuthn verifier (OpenZeppelin)"]
  end
  SDK -->|"tx via relayer or local fee payer (Ed25519 envelope)"| ACC
  AGENT["agent-sim<br/>(AI agent with budget)"] -->|"spend / escalate"| ACC
```

### 6.2 Components

**A. Contracts (`contracts/`, Rust, soroban-sdk 30.x, OpenZeppelin `stellar-accounts` v0.8)**

1. **`mldsa-verifier`** implements the OpenZeppelin v0.8 `Verifier` trait:
   ```rust
   pub trait Verifier {
       type KeyData: FromVal<Env, Val>;
       type SigData: FromVal<Env, Val>;
       fn verify(e: &Env, hash: Bytes, key_data: Self::KeyData, sig_data: Self::SigData) -> bool;
       fn canonicalize_key(e: &Env, key_data: Self::KeyData) -> Bytes;
       fn batch_canonicalize_key(e: &Env, key_data: Vec<Self::KeyData>) -> Vec<Bytes>;
   }
   ```
   - `KeyData = BytesN<32>`: SHA-256 commitment to the ML-DSA public key (keeps account storage small).
   - `SigData`: an XDR struct `{ public_key: Bytes, signature: Bytes }`.
   - `verify`: check that `sha256(public_key) == key_data`, pick the level from the key length (1312 bytes for ML-DSA-44, 1952 for ML-DSA-65), then call `env.crypto().ml_dsa_44_verify(&public_key, &hash, &signature, &CONTEXT)` with `CONTEXT = b"noha:auth:v1"`. An invalid signature traps (the host panics), which aborts authorization.
   - Stateless, no admin, no upgrade path. Exhaustive tests: valid vectors, wrong key, wrong context, wrong digest, truncated signature, wrong level.
   - The `hash` the account passes is OpenZeppelin v0.8's auth digest: `sha256(AuthDigestPreimage { account, signature_payload, context_rule_ids }.to_xdr())`. The off-chain signer must sign exactly these 32 bytes with the same context string.
2. **`presence-policy`**: a stateful OpenZeppelin policy (section 3.2). `heartbeat(account)` requires the account's authorization; `enforce(...)` rejects when the last heartbeat is older than *W*. It emits events (`heartbeat`, `presence_expired`) that contain no biometric data. Storage is keyed by smart account address and context rule ID, as OpenZeppelin requires for stateful policies.
3. **Spending and allowlist policies:** use OpenZeppelin's built-in policies where v0.8 has them (verify in R2). Otherwise write `spend-limit-policy` (rolling period cap per asset) and `allowlist-policy` (merchant addresses).
4. **`noha-account`**: an OpenZeppelin `SmartAccount` with these context rules (validate in R2):

   | Rule | Applies to | Signers | Policies |
   |---|---|---|---|
   | `presence` | calls to `presence-policy.heartbeat` | Neural (ML-DSA) | — |
   | `everyday` | token transfers up to the limit | Neural | Presence, spend limit (low) |
   | `high-value` | transfers above the everyday limit | Neural + Passkey (2 of 2) | spend limit (high) |
   | `agent` | agent purchases | Agent key | budget, merchant allowlist |
   | `agent-escalation` | agent purchases above budget | Agent + Neural | Presence |
   | `admin` | signer, rule and policy changes | Passkey + Guardian | timelock |

5. **`noha-factory`** (optional): deterministic account deployment from a salt, for onboarding.
6. **Deployment:** `make deploy-testnet` builds, deploys or reuses contracts idempotently, and writes `deployments/testnet.json` (contract IDs, WASM hashes, deployer public key). Contract IDs go in the README.

**B. ML-DSA signing implementation (R4 decides)**
- Requirements: FIPS 204 pure ML-DSA, external interface **with** a context string, seed-based key generation (`KeyGen_internal(ξ)`), identical output to the CAP-87 host check.
- Candidates to evaluate: a Python binding to a vetted C or Rust implementation (pyca/cryptography if it exposes ML-DSA, liboqs-python, RustCrypto `ml-dsa` via PyO3), and `dilithium-py` (pure-Python reference, fine for tests; not constant-time).
- Mandatory cross-check: sign with the chosen library and verify inside the Soroban host (contract unit tests with `testutils`) **and** on testnet. Starseal's approach (verifying `@noble/post-quantum` signatures against the host in CI) is a useful reference.
- Signing happens inside the neural engine process, right after unlock, so key material never crosses a process boundary.

**C. Neural engine (`services/neuro`, Python 3.12)**
- **Ingest:** MNE-LSL `StreamLSL` for any LSL EEG stream. Live: OpenMuse streams the Muse S Athena over LSL (stream group `Muse_EEG`). Replay: MNE-LSL `PlayerLSL` plays a recording as a looping mock live stream (CLI: `mne-lsl player <file> -n <name>`).
- **Montage:** the target is Muse-like (AF7, AF8, TP9, TP10). The PhysioNet EEG Motor Movement/Imagery montage leaves out TP9 and TP10, so use AF7, AF8, T9 and T10 as the stand-in (verify channel names in R5).
- **Preprocessing:** resample to a common rate, band-pass about 1–40 Hz, 50/60 Hz notch, re-reference, artifact detection (blinks, jaw clenches, motion), and a signal quality index per channel.
- **Model:** a Braindecode embedding network trained with metric learning (for example ArcFace or SupCon) on subject-disjoint splits, so it generalizes to people it has never seen (that's how enrollment works). Baseline: band power plus covariance features. Candidate backbones: EEGNet, ShallowFBCSPNet, Deep4Net, EEGConformer. Report both model and baseline.
- **Decisions:** cosine similarity against the template, thresholds calibrated on held-out subjects, and sequential evidence accumulation over sliding windows (SPRT-style), because continuous checking cuts error rates.
- **Presence state machine:** `LOCKED → ACQUIRING → CHALLENGE → PRESENT → DEGRADED → LOCKED`, with reasons (`no_signal`, `poor_contact`, `mismatch`, `challenge_failed`, `headset_off`).
- **Liveness:** random blink-pattern challenges detected on the frontal channels (AF7/AF8); optional eyes-closed alpha reactivity on TP9/TP10. In replay mode the user's response is simulated by splicing that subject's own recorded blink segments, labeled "simulated response" in the UI and API.
- **Vault:** section 3.1. BCH code via a vetted library (R7 decides), reliable-bit selection at enrollment, AES-256-GCM key wrap, ML-KEM-768 encrypted backup to a recovery key, revoke and reissue.
- **API:** FastAPI, REST plus a WebSocket at `/ws`, exactly per `packages/protocol` (Appendix A). Raw scores are never exposed. Attempts are rate-limited.
- **Heartbeats:** while `PRESENT`, sign and submit `presence-policy.heartbeat` every *T* seconds through the SDK path.
- **Recording mode:** explicit and consent-gated; writes FIF files locally for later replay. Nothing goes over the network.

**D. SDK (`packages/sdk`, TypeScript)**
- Build Soroban invocations with `@stellar/stellar-sdk` (Node 20+). Compute OpenZeppelin v0.8 auth digests, request signatures from the engine, and assemble `AuthPayload { signers: Map<Signer, Bytes>, context_rule_ids: Vec<u32> }`, where the external signer entry is `Signer::External(verifier_address, key_data)` mapped to `sig_data` XDR.
- Passkey signing and account deployment through Smart Account Kit, extended with the ML-DSA external signer.
- Fees: the OpenZeppelin Relayer if it supports testnet in R2, otherwise a local testnet fee payer funded by Friendbot at runtime.
- Simulate, submit and poll. Emit `chain.tx` events with explorer links (`https://stellar.expert/explorer/testnet/...`) and measured costs (CPU instructions, fee).

**E. Protocol (`packages/protocol`)**: the single contract between the UI and the backend. Pydantic models in `services/neuro` are the source of truth; generate JSON Schema, then TypeScript types, in CI; publish them as `@noha/protocol`. Version v0 is in Appendix A. Codex may refine it during Phase 1 and must log every change in `packages/protocol/CHANGELOG.md`.

**F. Mock server (`apps/mock`)**: replays deterministic scenarios (judge tour, impostor, headset off, attack runs, agent escalation) as REST and WebSocket traffic, recorded from real engine runs once they exist. This lets the UI be built with zero backend.

**G. Web app (`apps/web`, Next.js, TypeScript)**: Codex owns `src/lib/**` (API client, WebSocket hooks, stores, SDK glue, feature flags). Claude owns everything visual (section 13). Modes: `mock`, `replay`, `live`, always shown in the UI.

**H. ML (`ml/`)**: training and evaluation scripts, configs, a model card, and `ml/metrics/*.json`, which the Transparency screen reads. Pretrained weights for our own small model are released with the repo, or downloaded by script if large.

**I. Data (`data/`, scripts only)**: downloaders for PhysioNet EEGMMIDB and the public Muse 2 dataset, converters to FIF, Muse-like channel mapping, license notes, and a cache directory. Commit a small sample only if R5 confirms the license allows it.

**J. Agent simulator (`apps/agent-sim`)**: a scripted "AI agent" (no LLM required; optional LLM planner behind a flag) that buys from test merchant contracts within budget and requests neural escalation above it. Optional deeper integration: pay an x402 or MPP endpoint on testnet.

**K. Attacks (`services/attacks`)**: scripted, reproducible scenarios for the Attack Lab (section 7). Each one emits `attack.step` events and stores its results in `ml/metrics/attacks.json`.

### 6.3 Key flows

1. **Onboard:** choose source (replay subject or live headset) → signal check → enroll (two or more sessions; fast-forward allowed in replay, labeled) → generate recovery key and export the ML-KEM backup → register a passkey → deploy the smart account with its rules → fund on testnet.
2. **Everyday payment:** intent → engine confirms `PRESENT` and a recent liveness pass → unlock → sign digest → SDK submits → account checks the ML-DSA signature, the presence heartbeat and the limit → success hash.
3. **High-value payment:** same as above, plus a passkey signature (2 of 2).
4. **Headset off:** engine goes `LOCKED` → heartbeats stop → after *W* seconds the presence policy rejects everyday spends on-chain (show the failed transaction).
5. **Revoke and reissue:** new projection key → re-enroll → new helper data; in derive mode, also rotate the on-chain key with the admin rule. Show the old-versus-new bit difference (about 50% means unlinkable).
6. **Recovery:** lost headset or brain drift → passkey plus guardian, then timelock → replace the neural signer.
7. **Agent escalation:** the agent asks to spend above budget → the UI shows the request → neural approval → submitted as agent plus neural.

### 6.4 Data and privacy rules

- Raw EEG never leaves the engine process, except to local disk in explicit, consented recording mode. Never to the network.
- Templates, helper data and wrapped seeds are encrypted at rest. Backups use ML-KEM-768 plus AES-256-GCM.
- On-chain data is limited to public-key commitments, signatures, policy timestamps and counters. No biometric features, ever.
- Consent screen before recording anyone; a "delete my data" action that really deletes.

---

## 7. Threat model and Attack Lab

| Threat | Mitigation | Attack Lab demo (must actually run) |
|---|---|---|
| Impostor wears the headset | Embedding match, calibrated thresholds, sequential scoring | Replay a different subject → denied, score never crosses the threshold |
| Replay of the owner's recorded EEG | Random blink-pattern liveness challenge | Feed an old recording → challenge fails → locked |
| Synthetic EEG or hill-climbing against the matcher | No raw score oracle, rate limiting, liveness | Scripted hill-climber → lockout after N attempts, never accepted |
| Adversarial edits to a stolen recording | Liveness, presence, short heartbeat window | Perturbed recording → challenge fails |
| Stolen device (helper data plus wrapped seed) | Encryption at rest; the brain is required to unwrap | Attempt to unlock without a matching brain → fails; brute-force cost estimate shown |
| Forged ML-DSA signature | CAP-87 host check | Submit a forged signature → failed transaction hash on testnet |
| "Quantum break" of the Ed25519 fee payer (simulated) | Funds only movable by ML-DSA (plus passkey) | Give the attacker the fee payer's secret → its transfer from the smart account fails on-chain |
| Leaked template or helper data | Cancelable templates, reissue | Leak → reissue → old data useless, bit difference about 50% |
| Signature replay | Soroban auth nonces and expiration | Re-submit an old authorization → rejected |
| Owner not present but a signature exists | Presence Policy heartbeat window | Stop heartbeats → wait W seconds → everyday spend rejected on-chain |
| Malicious frontend | Engine shows the intent summary on its own channel; limits on-chain | Document; out of scope for full mitigation |

---

## 8. Tech stack (verify every version in Phase 1)

| Area | Choice | Notes |
|---|---|---|
| Contracts | Rust, soroban-sdk 30.x, OpenZeppelin `stellar-accounts` v0.8, Stellar CLI ≥ 30.0.1 | Testnet RPC: `https://soroban-testnet.stellar.org` |
| Engine | Python 3.12, uv, FastAPI, Pydantic, MNE-Python, MNE-LSL, OpenMuse, Braindecode, PyTorch, NumPy/SciPy | CPU-friendly defaults; GPU optional |
| Crypto | ML-DSA (R4 choice), ML-KEM-768, AES-256-GCM, HKDF-SHA3-256, BCH (R7 choice) | Cross-verified against the Soroban host |
| SDK | TypeScript, `@stellar/stellar-sdk`, Smart Account Kit, OpenZeppelin Relayer (if feasible) | Node 20+ |
| Web | Next.js (App Router), TypeScript, Tailwind CSS, Motion, Radix primitives, canvas/WebGL for signals | Claude may adjust; log changes in DECISIONS.md |
| Tests | cargo test (Soroban testutils), pytest (plus Hypothesis), Vitest, Playwright (judge path end-to-end) | |
| Tooling | pnpm workspaces, uv, cargo workspace, Make, GitHub Actions | Docker Compose as an optional judge path |

---

## 9. Repository layout

```
noha/
├─ AGENTS.md                 # judge-facing "How to run" + contributor pointer (Appendix B)
├─ README.md
├─ LICENSE                   # Apache-2.0 by default (OWNER may change)
├─ Makefile                  # setup, check, test, demo, dev, mock, data, train, eval, contracts, deploy-testnet, clean
├─ .githooks/commit-msg      # Appendix D
├─ contracts/                # Codex: cargo workspace
│  ├─ mldsa-verifier/  presence-policy/  spend-limit-policy/  allowlist-policy/
│  ├─ noha-account/  noha-factory/
├─ services/
│  ├─ neuro/                 # Codex: engine (ingest, model, presence, liveness, vault, signer, api)
│  └─ attacks/               # Codex: Attack Lab scenarios
├─ packages/
│  ├─ protocol/              # Codex: generated types + schemas + CHANGELOG
│  ├─ sdk/                   # Codex
│  └─ ui/                    # Claude: design-system components (optional package)
├─ apps/
│  ├─ web/                   # Claude: app/, components/, styles/ · Codex: src/lib/
│  ├─ mock/                  # Codex
│  └─ agent-sim/             # Codex
├─ ml/                       # Codex: train/, eval/, configs/, metrics/, MODEL_CARD.md
├─ data/                     # Codex: scripts only (+ licensed sample if allowed)
├─ deployments/testnet.json  # generated
├─ design/                   # Claude: Figma links, exported tokens, screenshots
└─ docs/
   ├─ agents/BRIEF.md  agents/UI_BRIEF.md  agents/REQUESTS.md
   ├─ PROGRESS.md  DECISIONS.md  ARCHITECTURE.md  SECURITY.md  THREAT_MODEL.md  onchain.md
   └─ research/              # R1..R11 outputs
```

---

## 10. Phases and acceptance criteria

There are no dates in this brief. Phases run in dependency order. Phase 5 (design) runs in parallel with Phases 2–4.

### Phase 0: Bootstrap (Codex)
- Create the layout from section 9. Pin toolchains (`rust-toolchain.toml`, `.node-version`, `.python-version`); enable pnpm through corepack; use uv for Python.
- `.gitignore` covers `CLAUDE.local.md`, `.claude/settings.local.json`, `.env*` (but not `.env.example`), data and model caches, `deployments/*.local.json`.
- Add `.githooks/commit-msg` (Appendix D); `make setup` runs `git config core.hooksPath .githooks`.
- Add LICENSE, AGENTS.md (Appendix B), `docs/PROGRESS.md`, `docs/DECISIONS.md`, `docs/agents/REQUESTS.md`.
- Create a skeleton `packages/protocol` with the v0 types from Appendix A, a skeleton `apps/mock` streaming fake events, and a scaffolded `apps/web` with `src/lib` stubs and a placeholder page that shows live mock events.
- Add a CI workflow (lint, typecheck, test, contract build).
- **Accept when:** a clean clone runs `make setup && make check` green; the hook rejects bad messages; `make mock` plus `pnpm --filter web dev` shows mock events streaming.

### Phase 1: Research (Codex)
Write each topic to `docs/research/<id>-<topic>.md` with **Findings, Sources (links), Decision, Open questions**. Record decisions in `docs/DECISIONS.md`.

| ID | Topic | Must answer |
|---|---|---|
| R1 | Stellar Protocol 30 / CAP-87 | Exact SDK API, context-string handling, metering cost of ML-DSA-44 versus Ed25519 verification, transaction size limits for a 1312 B key plus 2420 B signature in an auth entry, CLI ≥ 30.0.1 workflow |
| R2 | OpenZeppelin smart accounts v0.8 | `SmartAccount` and `Verifier` traits, `Signer::External` encoding, `AuthPayload`, context rules and how a call is matched to a rule, built-in policies (spend limits, thresholds), stateful policy storage rules, the Presence Policy design (section 3.2), WebAuthn verifier, Smart Account Kit, OpenZeppelin Relayer on testnet, auth digest computation in TypeScript |
| R3 | Prior art | Starseal (MIT, ML-DSA verifier for OpenZeppelin accounts), Nebula (XMSS plus Groth16 on Soroban), the SCF Falcon verifier project, Yneuro Neuro ID, World ID's MPC iris matching, passkey wallets. What exactly is new in Noha? Write the differentiation table. |
| R4 | ML-DSA implementations | Pick the signer library; prove byte-for-byte compatibility with CAP-87 (NIST/ACVP vectors plus host verification) |
| R5 | EEG sources and data | Muse S Athena specs, OpenMuse stream names and channels, MNE-LSL Player, PhysioNet EEGMMIDB (channels incl. AF7/AF8/T9/T10, runs, license), the public Muse 2 dataset (license), multi-session public datasets (e.g. from NeuroIDBench) |
| R6 | EEG biometrics state of the art | Braindecode backbones, metric-learning losses, cross-session evaluation, sequential decisions, target metrics. Papers: Fallahi et al. 2025, NeuroShield 2026, Arias-Cabarcos et al. USENIX Security 2021, NeuroIDBench, ear-EEG work. Optional benchmark of Meta's Universal Brain Model, respecting its license and scope. |
| R7 | Fuzzy extractors and cancelable biometrics | BCH library choice, parameters, reliable-bit selection, helper-data leakage, entropy estimation, unlinkability metrics |
| R8 | Liveness for EEG | Blink detection on AF7/AF8, alpha reactivity, challenge design, replay resistance, how to simulate it honestly in replay mode |
| R9 | Attacks on EEG authentication | Hill-climbing, adversarial edits to stolen recordings (arXiv 2609.01856), reaction spoofing; which ones the Attack Lab can reproduce |
| R10 | UI direction (for Claude) | Write `docs/research/ui-direction.md`: "liquid glass" / glassmorphism principles in 2026, contrast rules for translucent surfaces, motion principles, how to visualize live EEG well, dashboard references (links), open-licensed fonts, performance budget for `backdrop-filter` and WebGL. Keep it under about 150 lines: Claude's token budget is small. |
| R11 | Hackathon compliance | Rules, Resources tab (versions, docs), judge path expectations, Ideas tab (what others will likely build) |

- **Accept when:** all 11 docs exist, protocol v0 is confirmed or amended (with a CHANGELOG entry), and `docs/research/ui-direction.md` is ready for Claude.

### Phase 2: Quantum-safe account spine (Codex)
- `mldsa-verifier` with complete tests; `presence-policy`; spend and allowlist policies (or OpenZeppelin built-ins); `noha-account` rules; `make deploy-testnet`.
- SDK: auth digest, `AuthPayload`, signer interface (stub engine signer at first), fee payer or relayer, submit and poll, cost reporting.
- First real ML-DSA-authorized transfer on testnet, plus a deliberately forged signature that fails. Record both hashes in `docs/onchain.md` and the README.
- **Accept when:** `make deploy-testnet` is idempotent, contract and SDK tests pass, and both hashes resolve on the explorer.

### Phase 3: Neural engine (Codex)
- Ingest, replay, montage mapping, preprocessing, quality index.
- `ml/`: train and evaluate the embedding model and the baseline; `make train`, `make eval`; `ml/metrics/*.json`; `ml/MODEL_CARD.md`.
- Enrollment and verification, sequential scoring, presence state machine, liveness (live plus honest replay simulation).
- API and WebSocket per protocol; recorded fixtures exported to `apps/mock`.
- **Accept when:** `make eval` reproduces the published numbers, the engine runs in replay inside `make demo`, and every UI-facing event matches the protocol schema (validated in tests).

### Phase 4: Neural vault (Codex)
- Cancelable template, BCH fuzzy commitment, gate mode (default) and derive mode (flag), key wrap, ML-DSA signing in-process, ML-KEM-768 backup and restore, revoke and reissue, heartbeat sender.
- Property tests: genuine key-recovery rate, impostor recovery rate (expected 0 at the chosen parameters), unlinkability after reissue.
- **Accept when:** the full flow "unlock → sign → on-chain success" works end to end in replay mode, and the heartbeat-expiry rejection is demonstrated on testnet.

### Phase 5: Design (Claude in Figma; see UI_BRIEF.md)
- **Accept when:** the Figma file has foundations (variables), components, all priority screens with their states, and a prototype of the judge tour; the file link is recorded in `design/README.md`.

### Phase 6: UI build (Claude visual, Codex data layer)
- Claude builds against `apps/mock`; Codex wires `src/lib` to the real engine and SDK; switch to real data behind the mode flag.
- **Accept when:** every screen works in `mock` and `replay` modes, Playwright end-to-end tests of the judge tour pass, and Lighthouse accessibility is 90 or higher on key screens.

### Phase 7: Product modules (Codex backend, Claude UI)
- Agent guardrails: rules, `agent-sim`, escalation flow, optional x402/MPP payment.
- Attack Lab: every row of section 7 runs, with real on-chain hashes where relevant.
- Transparency: metrics charts (DET/ROC curves, FRR at fixed FAR, continuous-scoring gains, key-recovery rates, on-chain cost of ML-DSA versus Ed25519), plus the "what's real vs replayed" table.
- Recovery flows.
- **Accept when:** each module is reachable from the judge tour and backed by reproducible scripts.

### Phase 8: Live hardware (when the Muse S Athena is available)
- OpenMuse → LSL → engine in live mode; channel mapping and contact quality for the Athena.
- The owner (and consenting friends) enroll across several sessions and days. Re-run the metrics on real data and publish them separately from the public-dataset numbers.
- Add consented recordings as replay sources. Film live footage for the optional video.
- **Accept when:** live mode works end to end and is clearly marked in the UI. Replay mode remains the default judge path.

### Phase 9: Hardening and submission
- Run the judge path on a clean machine or container, following only the README.
- Run Playwright end-to-end on the judge tour, a performance pass and the security checklist (`docs/SECURITY.md`).
- Deploy the live link at `noha.network` (landing page plus hosted demo, section 11.1), with its mode clearly labeled.
- Final README (section 11.3); optional video; draft the DoraHacks BUIDL description for the owner (`docs/submission.md`).
- **Accept when:** a fresh clone runs `make demo`, finishes the judge tour, and shows live testnet hashes, with no manual steps beyond the README.

---

## 11. Demo and judge path

### 11.1 One command

`make demo` (also `pnpm demo`) must:
1. Check prerequisites (Node 20+, Python 3.12 via uv) and print clear fixes. Rust and the Stellar CLI are needed only for contract development, not for the demo.
2. Download and cache the public EEG data (or use the bundled licensed sample).
3. Start the MNE-LSL replay stream, the neural engine, the web app and (optionally) the agent simulator.
4. Generate throwaway testnet keys, fund them with Friendbot, and use the deployed contracts listed in `deployments/testnet.json` (deploy fresh if the IDs aren't reachable).
5. Open `http://localhost:3000` in Judge Mode.

An optional `docker compose up` path offers the same experience.

**Live link: `https://noha.network`.** Host the landing page plus a hosted demo there, and link it at the top of the README. The hosted demo runs in mock mode, or with a server-side replay engine on testnet; record the choice in `docs/DECISIONS.md`. It must show its mode chip as clearly as the local app does. The local `make demo` stays the full experience, and the hosted version is the fallback if a judge's local setup fails.

### 11.2 Judge Mode tour

1. **Meet Noha:** the problem in about 20 seconds.
2. **Choose a source:** a replay subject (labeled REPLAYED) or a live headset.
3. **Signal check:** per-electrode contact quality.
4. **Enroll:** fast-forward allowed in replay, and labeled as such.
5. **Create a quantum-safe account:** contract address plus an explorer link.
6. **Approve a payment with your mind:** presence plus liveness → transaction hash.
7. **Try to break it:** impostor → denied; forged signature → failed hash; simulated quantum break of the fee payer → funds stay put.
8. **Take the headset off:** locked; heartbeats stop; an everyday spend fails on-chain after *W* seconds.
9. **Revoke and reissue:** unlinkable new credential.
10. **Agent guardrails:** the agent spends within budget; an escalation needs your mind.
11. **Transparency:** metrics, limitations, and what's real versus replayed.

### 11.3 README must contain

What it does and who it's for; a 30-second GIF; **How to run** (the one command); prerequisites; a **What's real vs replayed** table; contract IDs and transaction hashes; architecture diagram; metrics with reproduction commands; limitations and security notes (testnet only, unaudited); data sources and licenses; acknowledgments (OpenZeppelin, MNE, Braindecode, PhysioNet, prior art); license.

### 11.4 Optional demo video (about 3 minutes)

Hook (deepfakes and quantum) → put on the headset (live footage if available, otherwise clearly labeled replay) → pay with your mind → Attack Lab montage → headset off and the chain refuses → agent escalation → close on metrics and honesty.

---

## 12. Engineering standards

- **Clarity over cleverness:** small modules, typed interfaces, no dead code, no commented-out blocks.
- **Formatting and linting:** Rust uses `cargo fmt` and `clippy -D warnings`. Python uses `ruff check` and `ruff format`, with pyright in strict mode for `services/`. TypeScript uses ESLint plus Prettier (or Biome), with `strict` on.
- **Tests:** every contract entry point; every protocol event schema; the vault (property tests); SDK digest vectors; the Playwright judge tour. `make check` runs everything fast; slow tests are marked and run in CI.
- **Docs:** each package has a short README (purpose, run, test). Public functions have docstrings that explain why, not what.
- **Config:** one `.env.example`; no secrets; defaults that work on testnet.
- **Licenses:** respect third-party licenses (OpenZeppelin MIT, MNE BSD-3, Braindecode BSD-3, datasets as found in R5). Never bundle Meta Universal Brain Model weights.
- **Performance budgets:** engine CPU use under one core in replay; UI at 60 fps on a 2021 laptop; first load under 3 seconds locally.

---

## 13. Two-agent collaboration protocol

### 13.1 Ownership

| Path | Owner | The other agent may |
|---|---|---|
| `contracts/`, `services/`, `packages/protocol/`, `packages/sdk/`, `apps/mock/`, `apps/agent-sim/`, `ml/`, `data/`, `scripts/`, CI, root configs, `Makefile`, `docs/` (except `docs/design/`) | Codex | Read only; ask through REQUESTS.md |
| `apps/web/src/lib/**` (API client, hooks, stores, SDK glue) | Codex | Read and import only |
| `apps/web/src/app/**`, `apps/web/src/components/**`, `apps/web/src/styles/**`, `packages/ui/`, `design/`, `docs/design/` | Claude | Read only |
| `apps/web/package.json` | Claude may add UI dependencies | Codex resolves lockfile conflicts at merge |
| README screenshots section | Claude provides images | Codex writes the text |

### 13.2 Worktrees and branches

- Codex works in the main checkout on branch `main`. Claude works in a separate worktree on branch `ui` (Appendix E). This gives each agent its own files and `node_modules`, so they never step on each other.
- Codex is the integration owner. When `ui` has a coherent batch and `make check` passes, Codex merges it into `main` with `git merge --no-ff ui` (git's default one-line merge message is fine) and resolves lockfile conflicts by regenerating with `pnpm install`.
- Claude brings in platform updates by merging `main` into `ui` when the protocol or `src/lib` changes.

### 13.3 Communication files

- `docs/agents/REQUESTS.md`: a table of `ID | From | To | Need | Status`. Examples: "a `presence.reason` field for the lock screen", "a mock scenario for agent escalation", "a UI dependency added".
- `docs/PROGRESS.md`: phase checklist, current focus, blockers.
- `docs/DECISIONS.md`: append-only decision log.

### 13.4 Saving Claude's tokens (Codex's job)

- Write `docs/research/ui-direction.md` (R10) so Claude doesn't have to research.
- Keep `@noha/protocol` types clean and documented; provide realistic mock scenarios.
- If Claude's budget runs out, Codex assembles the remaining screens from Claude's Figma components and screen specs (`docs/design/screens/*.md`), without inventing a new visual style.

---

## 14. Git and commit rules (both agents)

1. **One line only:** no body, no trailers. Format: `type(scope): summary`, at most 72 characters, imperative mood. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`, `style`, `revert`. Examples: `feat(contracts): add ML-DSA verifier for smart accounts`, `test(vault): cover impostor key recovery`, `docs(readme): add how to run section`.
2. **No AI attribution:** no `Co-authored-by`, no "Generated with…", no robot emoji, and no mention of AI tools in messages. The hook in Appendix D enforces this. In Claude Code, also turn attribution off in `.claude/settings.local.json` (Appendix C).
3. **Logical increments:** commit when one coherent, working unit is done: for example a contract plus its tests, an API endpoint plus its schema and tests, a screen, or a research doc. Not per file save, and not a whole phase in one commit. As a rough guide, one commit is one reviewable change of about 50–500 lines. Clean up local work-in-progress (amend or squash) before committing, so history reads as a clear sequence of steps.
4. **Every commit leaves `make check` green.**
5. **Stage your own paths explicitly** (`git add <paths>`). Never use `git add -A` across the other agent's areas. Never rewrite pushed history on `main`.
6. **Commit author** is the owner's configured git identity. Never change `user.name` or `user.email`.
7. **Reverts:** use `git revert --no-commit <sha>`, then commit with a one-line `revert(scope): ...` message.
8. **Never commit:** secrets, private keys, `.env` files, raw personal EEG recordings (unless the owner explicitly decides and the people recorded consented), datasets, large model files, `node_modules`, build output.
9. **Push** after each logical batch, so progress is visible.

---

## 15. Judging map and win checklist

Scoring: Working product 30 · Innovation 25 · Market fit 25 · Code quality 20. Anything unconfirmable counts as not done.

| Criterion | What earns it here | Checklist |
|---|---|---|
| **Working product (30)** | One command works on a clean machine; live testnet hashes; nothing hand-waved | ☐ `make demo` from a fresh clone ☐ Judge tour passes in Playwright ☐ Contract IDs plus success and failure hashes in the README ☐ Clear error messages if testnet is slow |
| **Innovation (25)** | Brain-presence plus post-quantum account; on-chain presence heartbeat; agent escalation by neural co-sign; Attack Lab | ☐ Differentiation table versus plain ML-DSA accounts (R3) ☐ Presence Policy demo ☐ Quantum-break simulation |
| **Market fit (25)** | Named users and why they'd use it | ☐ Treasury and RWA desks: deepfake-proof, quantum-safe human approval for large moves ☐ Agent economy: bounded autonomy with neural escalation ☐ Wearables: invisible continuous authentication ☐ Accessibility: hands-free approval ☐ Honest limits stated next to the pitch |
| **Code quality (20)** | Clean monorepo, tests, docs, typed protocol, small contracts | ☐ CI green ☐ Package READMEs ☐ Threat model ☐ No secrets ☐ Consistent one-line history |

---

## 16. Open decisions for the owner

1. **Name:** decided: Noha, with the domain `noha.network`.
2. **License:** Apache-2.0 by default (includes a patent grant), or MIT.
3. **Mainnet:** default no. Testnet satisfies the rules.
4. **Starseal:** default is to write our own verifier and cite Starseal as prior art. Reusing its MIT code is allowed with attribution.
5. **Agent briefs in the public repo:** default is to commit them under `docs/agents/`. Alternative: keep them outside the repo and import them locally.
6. **Recording people:** who gets recorded, consent forms, and whether any recordings are published as replay sources.
7. **x402/MPP depth** in the agent module.

---

## 17. References

**Hackathon**
- Details: https://dorahacks.io/hackathon/stellar-hacks-full-orbit/detail
- Rules: https://dorahacks.io/hackathon/stellar-hacks-full-orbit/rules
- Ideas: https://dorahacks.io/hackathon/stellar-hacks-full-orbit/ideas
- Resources: https://dorahacks.io/hackathon/stellar-hacks-full-orbit/resources

**Stellar and post-quantum**
- Bell (Protocol 30) upgrade guide: https://stellar.org/blog/developers/bell-protocol-30-upgrade-guide
- CAP-87: https://github.com/stellar/stellar-protocol/blob/master/core/cap-0087.md
- Host function PR: https://github.com/stellar/rs-soroban-env/pull/1737
- OpenZeppelin ML-DSA verifier request: https://github.com/OpenZeppelin/stellar-contracts/issues/1014
- SDF Quantum Preparedness Plan: https://stellar.org/blog/foundation-news/introducing-the-quantum-preparedness-plan
- DefiLlama quantum readiness (Stellar): https://defillama.com/quantum-readiness/stellar
- NIST PQC standardization: https://csrc.nist.gov/projects/post-quantum-cryptography/post-quantum-cryptography-standardization
- Ethereum quantum resistance: https://ethereum.org/roadmap/security/quantum-resistance/

**Smart accounts**
- OpenZeppelin smart accounts: https://docs.openzeppelin.com/stellar-contracts/accounts/smart-account
- Signers and verifiers: https://docs.openzeppelin.com/stellar-contracts/accounts/signers-and-verifiers
- Policies: https://docs.openzeppelin.com/stellar-contracts/accounts/policies
- Smart Account Kit: https://github.com/kalepail/smart-account-kit
- Stellar smart wallets guide: https://developers.stellar.org/docs/build/guides/contract-accounts/smart-wallets

**Prior art**
- Starseal: https://github.com/Starseal-soroban/Starseal
- Nebula (XMSS on Soroban): https://communityfund.stellar.org/project/rec8sDVZReCVrCYNr
- SCF Falcon verifier: https://communityfund.stellar.org/submissions/receJ5whfzBRWXFdW
- Yneuro Neuro ID: https://www.yneuro.com/ · CES 2027 honoree: https://www.ces.tech/ces-innovation-awards/2027/neuro-id/
- World ID private iris matching (MPC): https://eprint.iacr.org/2024/705

**EEG authentication research**
- Large-scale multi-session evaluation (Fallahi et al.): https://arxiv.org/abs/2501.17866
- NeuroShield (device-agnostic EEG authentication model): https://arxiv.org/abs/2606.20673
- Inexpensive brainwave authentication (USENIX Security 2021): https://www.usenix.org/conference/usenixsecurity21/presentation/arias-cabarcos
- NeuroIDBench: https://arxiv.org/abs/2402.08656
- Ear-EEG authentication: https://arxiv.org/abs/2507.12873
- Adversarial attacks on EEG authentication: https://arxiv.org/abs/2609.01856
- EEG adversarial attacks review: https://arxiv.org/abs/2102.02729

**EEG tools and data**
- MNE-LSL (PlayerLSL): https://mne.tools/mne-lsl/stable/
- OpenMuse (Muse S Athena): https://github.com/DominiqueMakowski/OpenMuse
- Muse S Athena overview: https://choosemuse.com/blogs/news/athena-vs-muse-s-g2-the-biggest-brain-tech-upgrade-yet
- PhysioNet EEG Motor Movement/Imagery: https://physionet.org/content/eegmmidb/1.0.0/
- Public Muse 2 dataset: https://github.com/yueeyue/Muse2-eeg
- Meta Universal Brain Model (license and scope): https://huggingface.co/facebook/universal-brain-base
- NeuralBench: https://arxiv.org/abs/2605.08495

**Agent tooling**
- Claude Code memory (CLAUDE.md, AGENTS.md, imports): https://code.claude.com/docs/en/memory
- Claude Code settings (attribution): https://code.claude.com/docs/en/settings-reference

---

## Appendix A: Protocol v0 (UI ↔ engine contract)

Base URL `http://localhost:8787`. WebSocket `ws://localhost:8787/ws`. All messages are `{ "type": string, "ts": number, "data": object }`. Every response and event includes `mode: "mock" | "replay" | "live"`.

**REST**

| Method and path | Purpose |
|---|---|
| `GET /health` | Engine, chain and data readiness |
| `GET /sources` | Available live LSL streams and replay subjects |
| `POST /session/source` | `{ kind: "replay" \| "live", subjectId?, streamName? }` |
| `POST /enroll/start` · `GET /enroll/status` · `POST /enroll/finish` | Enrollment wizard |
| `POST /liveness/challenge` | Returns `{ challengeId, pattern, deadline }` |
| `GET /account` | Address, signers, rules, balances, last heartbeat |
| `POST /intents` | `{ kind: "transfer" \| "rotate" \| "revoke" \| "agent_approve", params }` → `{ intentId, summary, requiredFactors }` |
| `POST /intents/{id}/approve` | Neural approval (presence plus liveness) → signature reference |
| `POST /intents/{id}/submit` | Submit to chain → `{ txHash }` |
| `POST /credential/reissue` | Revoke and reissue the neural credential |
| `GET /metrics` | Contents of `ml/metrics/*.json` |
| `POST /attacks/{scenario}/run` | Start an Attack Lab scenario → `{ runId }` |
| `GET /agent/requests` · `POST /agent/requests/{id}/{approve\|deny}` | Agent escalations |

**WebSocket events**

| type | data |
|---|---|
| `eeg.frame` | `{ fs, channels: { AF7: number[], AF8: number[], TP9: number[], TP10: number[] } }` |
| `eeg.quality` | `{ perChannel: { [ch]: 0..1 }, overall: 0..1 }` |
| `eeg.bands` | `{ [ch]: { delta, theta, alpha, beta, gamma } }` |
| `auth.score` | `{ confidence: 0..1, decision: "accept" \| "reject" \| "pending", windows: number }` (no raw score) |
| `presence.state` | `{ state: "LOCKED" \| "ACQUIRING" \| "CHALLENGE" \| "PRESENT" \| "DEGRADED", reason?, since }` |
| `liveness.challenge` / `liveness.result` | `{ id, pattern, deadline }` / `{ id, passed, simulated: boolean }` |
| `chain.tx` | `{ intentId, status: "built" \| "signed" \| "submitted" \| "success" \| "failed", hash?, explorerUrl?, cost?: { cpuInsns, feeStroops }, error? }` |
| `chain.heartbeat` | `{ lastAt, nextAt, windowSeconds, hash? }` |
| `agent.request` | `{ id, merchant, amount, asset, reason }` |
| `attack.step` | `{ runId, scenario, step, status, detail, hash? }` |
| `system.mode` | `{ mode, labels: string[] }` |

---

## Appendix B: AGENTS.md template (judge-facing; Codex creates it in Phase 0)

```markdown
# Noha

## How to run
Live demo (no setup): https://noha.network
Prerequisites: Node 20+, pnpm (via corepack), Python 3.12, uv.
One command: `make demo` → opens http://localhost:3000 in Judge Mode.
The demo replays public EEG recordings (labeled REPLAYED in the app) and uses Stellar testnet.
Contract IDs and sample transaction hashes: see README → "On-chain".

## For contributors
Read docs/agents/BRIEF.md (platform) or docs/agents/UI_BRIEF.md (UI) before changing code.
Commit messages: one line, `type(scope): summary`; the hook in .githooks enforces it.
```

---

## Appendix C: Claude Code setup files (UI worktree)

`CLAUDE.local.md` (gitignored; loads only the UI brief, so Claude skips AGENTS.md and this file):

```markdown
@docs/agents/UI_BRIEF.md
```

`.claude/settings.local.json` in the main checkout (gitignored; Claude Code reads the main checkout's file from worktrees too):

```json
{
  "attribution": { "commit": "", "pr": "", "sessionUrl": false }
}
```

---

## Appendix D: `.githooks/commit-msg`

```bash
#!/usr/bin/env bash
# Commit message rules: one line, Conventional Commits, max 72 chars, no AI attribution.
set -euo pipefail
msg_file="$1"
# Ignore git comment lines and blank lines.
content="$(grep -v '^#' "$msg_file" | grep -v '^[[:space:]]*$' || true)"
first="$(printf '%s\n' "$content" | head -n 1)"
count="$(printf '%s\n' "$content" | grep -c . || true)"
# Git's own merge messages are allowed as-is.
if [[ "$first" =~ ^Merge\  ]] && [[ "$count" -eq 1 ]]; then exit 0; fi
fail() { echo "commit-msg: $1" >&2; echo "  got: $first" >&2; exit 1; }
[[ "$count" -eq 1 ]] || fail "use exactly one line: no body, no trailers"
(( ${#first} <= 72 )) || fail "keep the message at 72 characters or fewer"
[[ "$first" =~ ^(feat|fix|docs|test|refactor|perf|build|ci|chore|style|revert)(\([a-z0-9._/-]+\))?!?:\ [^[:space:]].*$ ]] \
  || fail "format is 'type(scope): summary', e.g. 'feat(contracts): add ML-DSA verifier'"
if printf '%s' "$first" | grep -Eiq 'co-authored-by|signed-off-by|generated (with|by)|claude|codex|chatgpt|copilot|anthropic|openai|ai-generated|🤖'; then
  fail "no AI attribution or trailers in commit messages"
fi
exit 0
```

Install with `chmod +x .githooks/commit-msg && git config core.hooksPath .githooks` (`make setup` does both).

---

## Appendix E: Worktree commands

```bash
# from the main checkout (Codex works here, on main)
git worktree add ../noha-ui -b ui          # Claude's worktree
cp CLAUDE.local.md ../noha-ui/ 2>/dev/null || echo '@docs/agents/UI_BRIEF.md' > ../noha-ui/CLAUDE.local.md

# Codex, when ui has a coherent, green batch:
git merge --no-ff ui && pnpm install && make check

# Claude, to pick up platform changes (run inside ../noha-ui):
git merge main
```

---

## Appendix F: Glossary

- **EEG:** electroencephalography, the brain's electrical activity measured at the scalp.
- **LSL:** Lab Streaming Layer, a standard for streaming sensor data on a local network.
- **ML-DSA:** Module-Lattice Digital Signature Algorithm (NIST FIPS 204), a post-quantum signature scheme. ML-DSA-44 keys are 1312 bytes and signatures 2420 bytes.
- **ML-KEM:** Module-Lattice Key Encapsulation Mechanism (FIPS 203), post-quantum key agreement.
- **CAP-87:** the Stellar protocol change that adds ML-DSA verification host functions to Soroban.
- **Smart account, context rule, signer, verifier, policy:** OpenZeppelin's composable authorization model for Soroban contract accounts.
- **Auth digest:** the 32-byte hash that external signers sign in OpenZeppelin v0.8.
- **Fuzzy commitment / fuzzy extractor:** a way to get a stable secret from noisy readings using an error-correcting code and stored helper data.
- **Cancelable template:** a biometric template transformed with a secret key, so it can be revoked and reissued unlinkably.
- **EER, FAR, FRR:** equal error rate; false accept rate; false reject rate.
- **Liveness:** proof that a live person is responding now, not a recording.
- **Heartbeat:** a periodic, neural-signed on-chain call that proves recent presence.
