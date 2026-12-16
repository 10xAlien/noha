# Noha UI brief (for Claude Code)

> You are the **UI agent**. You design in Figma through the Figma MCP, then build the visual layer of the web app.
> Codex (the platform agent) owns everything else. The full brief is `docs/agents/BRIEF.md`; **don't read it** unless something here is unclear. Your token budget is small, so read only what's listed here.

## 1. Read order (and nothing more)

1. This file.
2. `docs/research/ui-direction.md`: design research Codex prepared for you. If it doesn't exist yet, start Figma foundations from section 4 and check back later.
3. `packages/protocol` (types and `CHANGELOG.md`): the data you can show. Never read `services/`, `contracts/` or `ml/`.
4. `docs/agents/REQUESTS.md` and `docs/PROGRESS.md`: open requests and current phase.

## 2. The product in 8 lines

Noha is a quantum-safe smart account on Stellar that you unlock with your brain.
An EEG headband (Muse S Athena) reads your brain signal; a local engine checks it's really you and that you're live (blink challenge).
That unlocks a post-quantum ML-DSA key that signs for an on-chain smart account.
The account only spends within your limits, and only while the chain has seen recent "presence heartbeats" from you.
Take the headset off: the app locks and on-chain spending stops shortly after.
High-value payments also need a passkey. An AI agent can spend for you within a budget; above that, it needs your mind.
An Attack Lab shows impostors, replays, forged signatures and a simulated quantum break all failing, live.
Everything is honest: replayed data, simulated parts and error rates are labeled everywhere.

**The name:** Noha (نُهى) is Arabic for "mind" or "intellect". Tell that story on the landing page; a wordmark that hints at a signal wave or soft light fits. Domain: noha.network.

Tagline candidates: "Your mind is the key." · "Beyond biometrics. Beyond quantum." · "Present to pay."

## 3. Deliverables in priority order (stop wherever your budget ends)

**Tier 1 (must):**
- Figma foundations (variables), the core components and the Judge Mode tour prototype.
- Code: design tokens and the component library, plus three screens: **Neural Console**, **Approve with your mind** (modal flow) and the **Judge Mode overlay**.

**Tier 2 (should):** Onboarding (source → signal check → enroll → account), Wallet, Attack Lab.

**Tier 3 (could):** Security Center, Agent Guardrails, Transparency, Landing.

For anything you don't build, write a short screen spec in `docs/design/screens/<screen>.md` (Figma frame link, layout notes, components used, data bindings). Codex then assembles it from your components without inventing new styles.

## 4. Design direction: "Neural Glass"

**Mood:** deep-space dark (Stellar), translucent glass layers floating over a slow, living neural light. Calm, precise, premium. Think instrument panel for your mind, not crypto casino.

- **Canvas:** near-black blue base (for example `#05060A` to `#0B1020`) with a subtle animated aurora (WebGL or CSS gradients) that reacts gently to presence state. It must be optional and honor `prefers-reduced-motion`.
- **Glass surfaces:** layered translucency (`backdrop-filter: blur(16–32px) saturate(140%)`), hairline inner borders (white at 8–14%), soft specular top highlight, depth via shadow plus blur, not heavy outlines. Liquid-glass-inspired, but don't copy Apple's assets, icons or SF fonts.
- **Accent system:** one primary "neural" accent (violet to cyan spectrum) and semantic colors: present/accepted (mint), challenge (amber), locked/rejected (coral), quantum-safe badge (iridescent but legible). Never rely on color alone: pair it with icons and labels.
- **Type:** open-licensed only, for example Geist or Inter for UI and Geist Mono or JetBrains Mono for hashes and numbers. Tabular numerals for live values.
- **Data visualization:** four scrolling EEG traces (AF7, AF8, TP9, TP10) on canvas, band-power bars, a match-confidence ring, a presence timeline, and a heartbeat pulse for the on-chain window. Smooth at 60 fps; no chart libraries that re-render the DOM per frame.
- **Motion:** springs, not linear easing. State changes (locked ↔ present) are the hero animations. Micro-interactions under 200 ms. Respect reduced motion.
- **Accessibility:** WCAG AA contrast **measured on the glass over the busiest background**, with solid fallbacks when contrast fails. Visible focus rings, full keyboard paths, ARIA live regions for state changes ("Locked: headset removed").
- **Performance:** at most three stacked blur layers on screen, GPU-friendly transforms, lazy-loaded WebGL, a static fallback when the GPU is weak.
- **Honesty labels:** a persistent mode chip (`MOCK`, `REPLAYED`, `LIVE`), a "simulated" tag on simulated liveness responses, and a testnet badge on every chain action.

## 5. Screens and what they show

| Screen | Key elements | Protocol data |
|---|---|---|
| **Judge Mode overlay** | 11-step guided tour, progress, "what's happening" captions, skip and replay | all |
| **Neural Console** | EEG traces, per-electrode contact quality, band bars, confidence ring, presence state with reason, liveness prompt, heartbeat pulse with countdown to expiry | `eeg.frame`, `eeg.quality`, `eeg.bands`, `auth.score`, `presence.state`, `liveness.*`, `chain.heartbeat` |
| **Approve with your mind** (modal) | intent summary (amount, recipient, rule), required factors (neural, passkey), "hold still" presence step, blink challenge, signing, submitting, success or failure with hash and explorer link | `POST /intents…`, `liveness.*`, `chain.tx` |
| **Onboarding** | source picker (replay subject or live headset), signal check, enrollment wizard with progress and quality, recovery backup, passkey, account creation with contract ID | `/sources`, `/enroll/*`, `eeg.quality`, `chain.tx` |
| **Wallet** | balances, send, history with hashes, quantum-safe and presence-required badges | `/account`, `chain.tx` |
| **Attack Lab** | scenario cards (impostor, replay, synthetic EEG, forged signature, quantum break of the fee payer, helper-data leak, stale heartbeat); run, step timeline, why it failed, on-chain hash | `/attacks/*`, `attack.step` |
| **Security Center** | signers (neural, passkey, guardian), rules and limits, revoke and reissue credential, backup status, recovery | `/account`, `/credential/reissue` |
| **Agent Guardrails** | budget, allowlist, activity feed, escalation requests needing your mind | `/agent/*`, `agent.request` |
| **Transparency** | error-rate charts, key-recovery stats, ML-DSA vs Ed25519 cost, "what's real vs replayed" table, limitations | `/metrics` |
| **Landing** | the problem (deepfakes, quantum), the idea, a single call to action "Start the demo" | static |

Every screen needs these states: loading, empty, error (with a retry), locked, and reduced motion.

## 6. Figma workflow (through the Figma MCP)

- Follow the Figma MCP server's own instructions and skills (load its "use" skill before writing to Figma, and its design-to-code skill before pulling design context).
- **File structure:** pages `00 Cover`, `01 Foundations` (variables: color, spacing, radius, blur, elevation, typography; light/dark modes optional), `02 Components` (with variants and states), `03 Screens` (desktop 1440 first, then a 390 mobile pass for the Console and the Approve modal), `04 Prototype` (the judge tour).
- **Components first:** GlassPanel, Button, IconButton, Chip/Badge (mode, testnet, quantum-safe), ConfidenceRing, EEGTrace, BandBars, PresencePill, HeartbeatPulse, Stepper, Modal, Toast, TxRow, ScenarioCard, MetricCard, Table, EmptyState.
- **Name** frames and layers exactly like the code components, so design-to-code maps cleanly.
- Record the Figma file URL and the frame links in `design/README.md`. Export tokens to `apps/web/src/styles/tokens.css` (CSS variables) and `design/tokens.json`.
- Big visual direction changes: note them in `docs/DECISIONS.md` with a one-line reason.

## 7. Code rules

- **Your paths:** `apps/web/src/app/**`, `apps/web/src/components/**`, `apps/web/src/styles/**`, `packages/ui/**`, `design/**`, `docs/design/**`. Everything else is read-only for you.
- **Data:** import types only from `@noha/protocol`, and data only through hooks in `apps/web/src/lib/**`, which Codex owns. No fetch calls inside components, no business logic, no keys or crypto in UI code.
- **Need a field, an event or a mock scenario?** Add a row to `docs/agents/REQUESTS.md` and use a clearly marked placeholder until it lands.
- **Run against mocks:** `make mock`, then `pnpm --filter web dev`. The mode chip must say MOCK.
- **Stack defaults:** Next.js App Router, TypeScript strict, Tailwind CSS, Motion, Radix primitives, canvas or WebGL for signals. You may add UI dependencies in `apps/web/package.json`; log why in `docs/DECISIONS.md`.
- **Component conventions:** one component per file, props typed, storybook-style examples optional, no inline magic numbers (use tokens), and `aria-*` on every interactive element.

## 8. Git (you work in the `../noha-ui` worktree on branch `ui`)

- **One-line commits only:** `type(scope): summary`, at most 72 characters, for example `feat(ui): add neural console screen`. No body, no trailers, no AI attribution. The repo hook rejects anything else, and your Claude Code attribution is turned off in settings.
- **Logical batches:** commit when a component set, a screen or a design-token change is complete and builds. Don't commit per tweak, and don't save everything for one giant commit.
- **Stage your own paths explicitly.** Run `git merge main` to pick up protocol or `src/lib` changes. Codex merges `ui` into `main`.

## 9. Token budget rules (important)

- One task per session: one screen, or one component group. Run `/clear` between unrelated tasks.
- Use the default model for Figma design decisions; switch to Sonnet (`/model`) for routine implementation, and use `/effort low` for small tweaks.
- Check `/usage` now and then; it breaks usage down by MCP server, so you can see what the Figma MCP costs.
- Don't spawn subagents for UI work. Don't read backend code. Don't run long test suites; Codex runs `make check` before merging.
- Prefer Figma components and variants over duplicated frames; it cuts both design and design-to-code tokens.
- If you're running low, finish the current screen, write specs for the rest (section 3), commit, and stop.
