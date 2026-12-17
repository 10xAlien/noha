# Noha design handoff

This is the UI design for Noha, ready to build. Figma is the source for anything visual. This guide covers what still images can't show: states, behaviour, modes, motion and copy. The design was exported on 17 Dec 2026.

| What | Where |
|---|---|
| Figma file | [Noha design](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI). The saved version "Handoff export, 17 Dec 2026" matches these files. |
| Screen PNGs | `docs/design/screens/<screen>-<width>.png`: 94 frames at 1x, lossless. Desktop frames are 1440 wide, phone frames 390 and the flow map 3111. Long marketing pages are full height. |
| Design tokens | `packages/ui/tokens.css` (CSS variables) and `packages/ui/tokens.json` (DTCG) |
| Icons and brand mark | `packages/ui/icons/` and `packages/ui/brand/`, described in `packages/ui/README.md` |
| Marketing specs | [`screens/landing.md`](screens/landing.md) for Home and [`screens/marketing-pages.md`](screens/marketing-pages.md) for the other pages |

To open a Figma node, use `https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=<id>`, writing the `:` in the id as `-`: node `11:2` is `node-id=11-2`. The links below are already written this way.

**Contents:** [1 Ground rules](#1-ground-rules) · [2 Tokens](#2-tokens) · [3 Screens](#3-screens) · [4 Components](#4-components) · [5 Layout](#5-layout) · [6 What the PNGs don't show](#6-what-the-pngs-dont-show) · [7 Copy](#7-copy) · [8 Example data](#8-example-data) · [9 Open questions and known gaps](#9-open-questions-and-known-gaps) · [10 Attribution](#10-attribution)

## 1. Ground rules

- **Components:** build every screen from the components in [section 4](#4-components). Code components take the Figma names (`GlassPanel`, `PresencePill` and so on), and variant axes become props.
- **Tokens only:** no raw colours, sizes, radii or durations in components.
- **Real data:** Figma shows example data ([section 8](#8-example-data)). Bind every value to `@noha/protocol` data through the hooks in `apps/web/src/lib`, and never copy a number from a PNG.
- **Sizes:** desktop comes first, at 1440 × 900. The phone pass at 390 covers the Console, the Wallet, the Approve sheet and the marketing Home page ([5.5](#55-phone-390)).
- **Actions:** each view has one white primary action. Every other control is glass or ghost.
- **No scaling:** never scale a component to make it fit. Reflow it or use its compact variant. No text is smaller than 11 px.
- **Colour:** colour never carries meaning alone. Every state also has a word and an icon.
- **Honesty:** every screen says whether it shows LIVE, REPLAYED or MOCK data ([6.3](#63-live-replayed-and-mock)).
- **Conflicts:** where a PNG and this guide disagree, this guide wins. [Section 9](#9-open-questions-and-known-gaps) lists the known cases.

## 2. Tokens

`tokens.css` defines every token on `:root`, and `tokens.json` holds the same values. Both are exported from the Figma variables and styles, so don't edit them by hand. Import `tokens.css` once at the app root, before any component styles.

| Group | Tokens | Notes |
|---|---|---|
| Primitives | `--ink-50`…`--ink-950`, `--blue-*`, `--ember-*`, `--mint-*`, `--amber-*`, `--coral-*`, `--white-00`…`--white-40`, and mixes such as `--ink950-90` | Components use the semantic tokens, not these. |
| Surfaces | `--color-bg-{canvas,raised,scrim}`, `--color-glass-{tint,sheen,hover,solid,border,border-strong,highlight}`, `--color-border-input` | `glass-tint` is ink-950 at 90%. `glass-solid` is the fallback surface. |
| Text and icons | `--color-text-{primary,secondary,tertiary,disabled,on-accent,link}`, `--color-icon-{default,muted}`, `--color-focus-ring` | On a panel over the brightest light, primary, secondary and tertiary text measure 17.4:1, 10.6:1 and 6.5:1. Straight on the light they measure far less ([6.7](#67-accessibility)). |
| Action | `--color-action-primary`, `--color-accent-{primary,primary-strong,secondary,text,subtle,subtle-border}` | The primary action is white (ink-50) with `--color-text-on-accent`. |
| Status | `--color-status-{present,challenge,locked,info,neutral}-{fg,text,bg,border}` | Use these for words and small marks only. Present is mint, challenge amber, locked coral. |
| Signal | `--color-eeg-{af7,af8,tp9,tp10}`, `--color-band-{delta,theta,alpha,beta,gamma}`, `--color-chart-{grid,track}`, `--color-quantum-{a,b,c}` | All four channels share one blue (blue-300); the channel label tells them apart. |
| Light | `--atmosphere-{neutral,present,challenge,locked}`, `--color-atmosphere-<state>-{core,deep}`, `--atmosphere-grain-opacity` (0.07) | This is the single light behind everything. |
| Space | `--space-0`…`--space-20` | 0 to 80 px on a 4 px grid |
| Radius | `--radius-xs` 6, `-sm` 10, `-md` 14, `-lg` 24, `-xl` 28, `-full` 999 | |
| Blur | `--blur-sm` 20, `-md` 40, `-lg` 56, `-atmosphere` 160 | These are Figma radii. CSS `blur()` takes half: `blur(calc(var(--blur-md) / 2))`. The `--backdrop-*` recipes already do this. |
| Size and stroke | `--size-control-{sm,md,lg}` 32/40/48, `--size-icon-{sm,md}` 16/20, `--stroke-{hairline,trace,ring}` 1/1.5/6 | |
| Type | `--font-ui` (Geist), `--font-mono` (Geist Mono), `--font-brand` (Readex Pro). Styles: `--text-display-{2xl,xl,l}`, `--text-heading-{h1,h2,h3}`, `--text-body-{xl,l,m,s}`, `--text-label-{m,s}`, `--text-number-{hero,xl,l}`, `--text-mono-{m,s}`, `--text-brand-{logotype,meaning,wordmark-m,wordmark-xl}` | Each style is a `font` shorthand with a `-tracking` partner: `font: var(--text-body-m); letter-spacing: var(--text-body-m-tracking)`. |
| Effects | `--shadow-glass-{panel,raised,chip,liquid}`, `--backdrop-glass-{panel,raised,chip,liquid}`, `--shadow-focus-ring` | |
| Gradients | `--gradient-{panel-sheen,sheen,edge,platinum}` | |
| Motion | `--duration-{instant,fast,base,slow,hero}` 90/140/200/320/640 ms, `--spring-{snappy,gentle,hero}`, `--ease-out-soft` | Each spring is `stiffness damping mass` for Motion: snappy is 420 32 1, gentle 260 30 1 and hero 170 22 1. Durations become 0 under `prefers-reduced-motion`. |

Recipes:

- **Glass panel** (`GlassPanel` Elevation=Panel):
  - Fill `--color-glass-tint` with `--gradient-panel-sheen` on top, at radius `--radius-lg`.
  - Shadow `--shadow-glass-panel`, and `backdrop-filter: var(--backdrop-glass-panel)`.
  - Draw the 1 px inside edge with `--gradient-edge` in a `::before`, masked with `mask-composite: exclude`; `border-image` would break the radius.
- **Raised** (modals, dialogs and the PresencePanel): the same recipe with `--radius-xl`, `--shadow-glass-raised` and `--backdrop-glass-raised`.
- **Solid fallback:** `--color-glass-solid` with no backdrop blur. Use it when `backdrop-filter` is unsupported, the GPU is weak, or contrast fails over the light.
- **Controls:**
  - Chips use `--backdrop-glass-chip` and `--shadow-glass-chip`.
  - Round actions, icon buttons and secondary buttons are liquid glass ([9.11](#9-open-questions-and-known-gaps)). Their CSS fallback is `--backdrop-glass-liquid` with `--shadow-glass-liquid`.
- **Focus:** `box-shadow: var(--shadow-focus-ring)`, a 2 px canvas gap then a 4 px blue ring, on the control's own radius.
- **Numbers:** set `font-variant-numeric: tabular-nums` on every amount, countdown, percentage and live value. Amounts use Geist (`--text-number-*`). Geist Mono is only for hashes, addresses and signal values.
- **The light:**
  - Paint `--atmosphere-<state>` on the canvas behind everything, with film grain at `--atmosphere-grain-opacity`.
  - It follows `presence.state`: PRESENT uses `present` (blue), CHALLENGE `challenge` (ember) and LOCKED `locked` (graphite). ACQUIRING and DEGRADED use `neutral` (dim blue).
  - Cross-fade between states with the `hero` spring. Keep it static under reduced motion.
- **Not exported:** the Figma-only *Ticket meter* variables, which set the IntentSummary daily-limit bar widths in mockups. Compute the bar from the amounts.

## 3. Screens

### 3.1 Desktop app (page 03 Screens, 1440 × 900)

The [flow map](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=43-3619) (`user-flow-3111.png`) places every screen in six lanes:
- first run
- every day
- lock and unlock
- prove it
- control
- Judge Mode

Each table below is one section of page 03.

**[01 · Onboarding](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=41-3879)**

| Frame | Figma | PNG |
|---|---|---|
| 1 Welcome | [`57:4843`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=57-4843) | `onboarding-1-welcome-1440.png` |
| 2 Signal source | [`61:4878`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=61-4878) | `onboarding-2-signal-source-1440.png` |
| 3 Signal check | [`61:5043`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=61-5043) | `onboarding-3-signal-check-1440.png` |
| 3b Sensors off (error) | [`118:14078`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=118-14078) | `onboarding-3b-sensors-off-1440.png` |
| 4 Learn your signal | [`61:5263`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=61-5263) | `onboarding-4-learn-your-signal-1440.png` |
| 4b Signal dropped (error) | [`118:14259`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=118-14259) | `onboarding-4b-signal-dropped-1440.png` |
| 5 Recovery kit | [`62:5243`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=62-5243) | `onboarding-5-recovery-kit-1440.png` |
| 6 Passkey (planned, [9.3](#9-open-questions-and-known-gaps)) | [`62:5424`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=62-5424) | `onboarding-6-passkey-1440.png` |
| 7 Create account | [`62:5619`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=62-5619) | `onboarding-7-create-account-1440.png` |
| 7b Account not created (error) | [`118:14399`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=118-14399) | `onboarding-7b-account-not-created-1440.png` |
| 8 You're in | [`62:5812`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=62-5812) | `onboarding-8-youre-in-1440.png` |
| Restore 1 Load kit (from Welcome, "Restore account") | [`111:10551`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=111-10551) | `restore-1-load-kit-1440.png` |
| Restore 2 Unlock kit | [`111:10733`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=111-10733) | `restore-2-unlock-kit-1440.png` |
| Restore 3 Wrong passphrase (error) | [`111:10921`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=111-10921) | `restore-3-wrong-passphrase-1440.png` |
| Restore 4 Put on your headset | [`111:11459`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=111-11459) | `restore-4-put-on-your-headset-1440.png` |
| Restore 5 Prove it's you | [`111:11645`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=111-11645) | `restore-5-prove-its-you-1440.png` |
| Restore 6 Account restored | [`111:11879`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=111-11879) | `restore-6-account-restored-1440.png` |
| Restore 7 Not verified (error) | [`111:12066`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=111-12066) | `restore-7-not-verified-1440.png` |

**[02 · Neural Console & presence](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=41-3883)**

| Frame | Figma | PNG |
|---|---|---|
| Neural Console, present | [`11:2`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=11-2) | `neural-console-present-1440.png` |
| Acquiring (loading) | [`17:3196`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=17-3196) | `neural-console-acquiring-1440.png` |
| Locked | [`17:2573`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=17-2573) | `neural-console-locked-1440.png` |
| Engine offline (error) | [`17:3768`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=17-3768) | `neural-console-engine-offline-1440.png` |
| Presence 1 Locked (panel open over Send) | [`90:7187`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=90-7187) | `presence-1-locked-1440.png` |
| Presence 2 Checking signal | [`90:7218`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=90-7218) | `presence-2-checking-signal-1440.png` |
| Presence 3 Blink | [`90:7249`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=90-7249) | `presence-3-blink-1440.png` |
| Presence 4 Unlocked | [`90:7280`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=90-7280) | `presence-4-unlocked-1440.png` |
| Presence 5 Signal weak | [`90:7308`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=90-7308) | `presence-5-signal-weak-1440.png` |

**[03 · Wallet & send](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=41-3887)**

| Frame | Figma | PNG |
|---|---|---|
| Wallet | [`31:3242`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=31-3242) | `wallet-1440.png` |
| Wallet / Empty | [`116:12910`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=116-12910) | `wallet-empty-1440.png` |
| Wallet / History (title "Activity") | [`116:12161`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=116-12161) | `wallet-history-1440.png` |
| Wallet / Transaction | [`115:11796`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=115-11796) | `wallet-transaction-1440.png` |
| Wallet / Receive | [`115:11659`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=115-11659) | `wallet-receive-1440.png` |
| Send 1 Contact | [`75:5484`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=75-5484) | `send-1-contact-1440.png` |
| Send 2 New address | [`90:7131`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=90-7131) | `send-2-new-address-1440.png` |
| Send 3 Invalid address (error) | [`90:7159`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=90-7159) | `send-3-invalid-address-1440.png` |
| Send 4 Passkey needed (planned, [9.3](#9-open-questions-and-known-gaps)) | [`77:5695`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=77-5695) | `send-4-passkey-needed-1440.png` |
| Send 5 Over limit | [`77:6156`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=77-6156) | `send-5-over-limit-1440.png` |
| Send 6 Locked | [`77:6613`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=77-6613) | `send-6-locked-1440.png` |

**[04 · Approve with your mind](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=41-3891)**

| Frame | Figma | PNG |
|---|---|---|
| 1 Intent | [`13:434`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=13-434) | `approve-1-intent-1440.png` |
| 2 Presence | [`13:890`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=13-890) | `approve-2-presence-1440.png` |
| 3 Blink | [`13:1269`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=13-1269) | `approve-3-blink-1440.png` |
| 4 Sign | [`13:1650`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=13-1650) | `approve-4-sign-1440.png` |
| 5 Submit | [`53:4620`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=53-4620) | `approve-5-submit-1440.png` |
| 6 Sent | [`13:2053`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=13-2053) | `approve-6-sent-1440.png` |
| 7 Refused | [`13:2463`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=13-2463) | `approve-7-refused-1440.png` |

**[05 · Attack Lab](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=82-6266)**

| Frame | Figma | PNG |
|---|---|---|
| 1 Overview | [`82:6270`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=82-6270) | `attack-lab-1-overview-1440.png` |
| 2 Running | [`82:6855`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=82-6855) | `attack-lab-2-running-1440.png` |
| 3 Blocked | [`82:7458`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=82-7458) | `attack-lab-3-blocked-1440.png` |
| 4 Blocked on chain | [`117:12703`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=117-12703) | `attack-lab-4-blocked-on-chain-1440.png` |
| 5 Got through, capped | [`117:13139`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=117-13139) | `attack-lab-5-got-through-capped-1440.png` |
| 6 Run failed (error) | [`117:13587`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=117-13587) | `attack-lab-6-run-failed-1440.png` |

**[06 · Transparency](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=95-9789)**

| Frame | Figma | PNG |
|---|---|---|
| 1 Overview | [`95:9793`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=95-9793) | `transparency-1-overview-1440.png` |
| 2 Not measured yet (empty, MOCK) | [`117:14190`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=117-14190) | `transparency-2-not-measured-yet-1440.png` |

**[07 · Security](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=98-10153)**

| Frame | Figma | PNG |
|---|---|---|
| 1 Overview | [`98:10157`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=98-10157) | `security-1-overview-1440.png` |
| 2 Reissue, confirm | [`112:11122`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=112-11122) | `security-2-reissue-confirm-1440.png` |
| 3 Reissue, learning | [`99:9541`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=99-9541) | `security-3-reissue-learning-1440.png` |
| 4 Reissue, save new kit | [`112:11466`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=112-11466) | `security-4-reissue-save-new-kit-1440.png` |
| 5 Reissued | [`112:11831`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=112-11831) | `security-5-reissued-1440.png` |

**[08 · Agent guardrails](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=100-10838)**

| Frame | Figma | PNG |
|---|---|---|
| 1 Guardrails | [`100:10842`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=100-10842) | `agents-1-guardrails-1440.png` |
| 2 Escalation (ApproveModal for an agent request) | [`100:11366`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=100-11366) | `agents-2-escalation-1440.png` |
| 3 No agent yet (empty) | [`117:14607`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=117-14607) | `agents-3-no-agent-yet-1440.png` |

### 3.2 Judge Mode tour (page 05 Prototype, 1440 × 900)

The sidebar's "Judge mode" button starts the tour. Each step dims the app, cuts a spotlight around one part of it and shows a `JudgeCaption`. Section [5.3](#53-overlays) gives the geometry and [7.4](#74-judge-mode-captions) the captions. The prototype on page 05 clicks through the steps.

| Step | Title | Spotlight on | Figma | PNG |
|---|---|---|---|---|
| 0 | (the Console before the tour starts) | none | [`14:2`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-2) | `tour-00-console-1440.png` |
| 1 | Meet Noha | none; the caption is a centred intro card | [`14:706`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-706) | `tour-01-meet-noha-1440.png` |
| 2 | Choose a source | the ModeChip | [`14:1075`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-1075) | `tour-02-choose-a-source-1440.png` |
| 3 | Signal check | the Live EEG panel | [`14:1414`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-1414) | `tour-03-signal-check-1440.png` |
| 4 | Enroll | the Match confidence panel | [`14:1742`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-1742) | `tour-04-enroll-1440.png` |
| 5 | Create a quantum-safe account | the Smart account panel | [`14:2081`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-2081) | `tour-05-quantum-safe-account-1440.png` |
| 6 | Approve a payment with your mind | the ApproveModal (Presence step) over its own scrim | [`14:2420`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-2420) | `tour-06-approve-with-your-mind-1440.png` |
| 7 | Try to break it | the Attack Lab run panel | [`14:3197`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-3197) | `tour-07-try-to-break-it-1440.png` |
| 8 | Take the headset off | the Presence window panel, with the toast "Everyday spend refused on-chain" | [`14:3482`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-3482) | `tour-08-take-the-headset-off-1440.png` |
| 9 | Reissue your credential | the toast "Credential reissued" | [`14:4163`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-4163) | `tour-09-reissue-your-credential-1440.png` |
| 10 | Agent guardrails | the agent-request ApproveModal over its own scrim | [`14:4518`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-4518) | `tour-10-agent-guardrails-1440.png` |
| 11 | Transparency | the Evidence row (results and cost) | [`14:4936`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=14-4936) | `tour-11-transparency-1440.png` |

Changes made to the tour on 17 Dec for this handoff:
- An earlier cleanup had hidden the captions on steps 1 and 7; they show again.
- Steps 7 and 11 had used first-pass layouts with placeholder numbers. They now show the current Attack Lab and Transparency screens.
- Steps 6 and 10 now show the modal at full size, and step 10 uses the Agents escalation request.
- The copy for steps 2, 4, 9 and 11 now matches the flows.

### 3.3 Marketing site (page 04 Marketing, 1440 wide)

| Page | Figma | PNG | Spec |
|---|---|---|---|
| Home | [`130:37`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=130-37) | `site-home-1440.png` | [landing.md](screens/landing.md) |
| Home, video opens | [`133:1060`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1060) | `site-home-video-1-opens-1440.png` | landing.md |
| Home, video playing | [`133:1403`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1403) | `site-home-video-2-playing-1440.png` | landing.md |
| Home, video paused with chapters | [`133:1574`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1574) | `site-home-video-3-paused-chapters-1440.png` | landing.md |
| Home, video ended | [`133:1772`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1772) | `site-home-video-4-ended-1440.png` | landing.md |
| Home, scrolled with the sticky nav | [`133:2189`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-2189) | `site-home-scrolled-sticky-nav-1440.png` | landing.md |
| How it works | [`135:2944`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=135-2944) | `site-how-it-works-1440.png` | [marketing-pages.md](screens/marketing-pages.md) |
| Security | [`138:3318`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=138-3318) | `site-security-1440.png` | marketing-pages.md |
| Research | [`138:3571`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=138-3571) | `site-research-1440.png` | marketing-pages.md |
| Developers | [`139:5411`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=139-5411) | `site-developers-1440.png` | marketing-pages.md |
| About | [`139:5723`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=139-5723) | `site-about-1440.png` | marketing-pages.md |
| FAQ | [`140:4225`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=140-4225) | `site-faq-1440.png` | marketing-pages.md |
| 404 | [`140:4424`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=140-4424) | `site-404-1440.png` | marketing-pages.md |

### 3.4 Phone (page 06 Mobile, 390 wide)

| Frame | Figma | PNG |
|---|---|---|
| Neural Console | [`17:4079`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=17-4079) | `neural-console-present-390.png` |
| Wallet | [`32:3485`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=32-3485) | `wallet-390.png` |
| Approve sheet, 1 Intent | [`145:562`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=145-562) | `approve-1-intent-390.png` |
| Approve sheet, 3 Blink | [`145:724`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=145-724) | `approve-3-blink-390.png` |
| Approve sheet, 6 Sent | [`145:804`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=145-804) | `approve-6-sent-390.png` |
| Home | [`147:669`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=147-669) | `site-home-390.png` |
| Home, menu open | [`156:1396`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=156-1396) | `site-home-menu-390.png` |

## 4. Components

The components live on page 02 Components. `Logo` and `Wordmark` are on page 01 Foundations, under Brand. Each component's Figma description repeats its notes, and Dev Mode shows them.

In the tables:
- Variant axes are written `Axis: values`, and each axis becomes a prop.
- Properties are text props unless marked *bool* (boolean) or *slot* (an instance or icon you pass in).

**Core**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| GlassPanel | `4:27` | Elevation: Panel, Raised · Surface: Glass, Solid | eyebrow, title, showHeader *bool*, content *slot* | Radius 24 (Panel) or 28 (Raised), padding 24, gap 16. Glass is tint, sheen and backdrop blur; Solid is the fallback. Stack at most three blur layers. |
| Button | `4:108` | Variant: Primary, Secondary, Ghost, Danger · State: Default, Hover, Pressed, Focus, Disabled | label, showIcon *bool*, icon *slot* | 40 tall, pill. Primary is the white pill: one per view, for the action that needs your mind. Disabled is 40% opacity and not focusable. |
| IconButton | `4:141` | Variant: Secondary, Ghost · State: Default, Hover, Focus, Disabled | icon *slot* | 40 × 40, round. Always set `aria-label`. |
| Chip | `5:74` | Tone: Neutral, Info, Present, Challenge, Locked, Accent | label, showIcon *bool*, icon *slot* | Always an icon plus a word. "Simulated" is Neutral with the test-tube icon. |
| ModeChip | `5:91` | Mode: MOCK, REPLAYED, LIVE | showHint *bool* | Bound to `system.mode` `{ mode, labels }`. Reads "Mock · Testnet", "Replay · Testnet" or "Live · Testnet". MOCK has a dashed edge so it never reads as real. It is in the TopBar on every screen. Show the event's `labels` too ([9.1](#9-open-questions-and-known-gaps)). |
| TestnetBadge | `5:92` | — | — | Reads "Testnet". The marketing nav uses it; for the app, see [9.2](#9-open-questions-and-known-gaps). |
| QuantumBadge | `5:95` | — | — | "Quantum-safe · ML-DSA" with a platinum hairline. Goes on the account and on ML-DSA-44 signatures. |
| PresencePill | `5:142` | State: LOCKED, ACQUIRING, CHALLENGE, PRESENT, DEGRADED | — | Bound to `presence.state` `{ state, reason, since }`; [7.2](#72-app-shell-and-shared-parts) puts each `reason` into words. Opens the PresencePanel. Announce changes politely, for example "Locked: headset removed". |

**Data viz**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| ConfidenceRing | `6:122` | Decision: Pending, Accept, Reject | — | `auth.score` `{ confidence, decision, windows }`. A tick marks the accept threshold. Shows confidence as a percentage, never a raw model score. |
| EEGTrace | `6:255` | Channel: AF7, AF8, TP9, TP10 · Contact: Good, Poor, Off | — | One electrode row. Draw the trace on `<canvas>` at 60 fps from `eeg.frame`, with no per-frame DOM. Only MOCK sends frames ([6.3](#63-live-replayed-and-mock)). Contact comes from `eeg.quality` ([6.4](#64-protocol-data-to-component-states)). |
| BandBars | `6:256` | — | — | `eeg.bands` for the selected channel or the mean: δ, θ, α, β, γ. |
| HeartbeatPulse | `6:335` | State: Healthy, Expiring, Expired | — | `chain.heartbeat` `{ lastAt, nextAt, windowSeconds, hash }`. Expiring below 25% of the window ([6.4](#64-protocol-data-to-component-states)). |
| Atmosphere | `6:352` | State: Neutral, Present, Challenge, Locked | — | The light behind the app, using the `--atmosphere-*` tokens. |

**Feedback and flow**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| Modal | `7:136` | — | title, subtitle, content *slot*, footer *slot* | Raised dialog over the scrim, built on a Radix Dialog. The Security and Restore dialogs follow it at 560 wide. |
| Toast | `7:214` | Tone: Info, Success, Warning, Error | — | 400 wide. Error stays until dismissed; the others leave after 6 s. |
| EmptyState | `7:261` | Kind: Empty, Error, Loading, Locked | — | Each kind has a title, a message and an action ([6.2](#62-loading-empty-error-and-locked)). |

**Records**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| TxRow | `8:301` | Status: Pending, Success, Failed | — | `chain.tx` `{ status, hash, explorerUrl, error }`, mapped in [6.4](#64-protocol-data-to-component-states). The hash is copyable, and the explorer link opens `explorerUrl`. |

**Shell and tour**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| Logo | `10:296` | Kind: Full, Mark | — | Mark: a white ring crossed by a signal wave (`packages/ui/brand/logo-mark.svg`). Full adds the "noha" logotype and "نُهى · mind" as live text (`--text-brand-logotype`, `--text-brand-meaning`). |
| Wordmark | `105:69` | Size: M, XL | — | نُهى as live text in `--font-brand` (`--text-brand-wordmark-m`, `-xl`) with `lang="ar"`. |
| NavItem | `10:318` | State: Default, Hover, Active | label, icon *slot* | Active uses `aria-current="page"`. |
| Sidebar | `10:319` | — | — | 232 wide. Becomes the tab bar under 768 px ([5.5](#55-phone-390)). |
| TopBar | `10:397` | — | title, subtitle | The ModeChip and PresencePill sit on the right on every screen. |
| AppShell | `10:420` | — | content *slot* | Atmosphere, Sidebar and the content column ([5.1](#51-app-shell)). |
| TourProgress | `10:612` | Step: 1–11 | — | `role="progressbar"`, `aria-valuenow`, `aria-valuemax="11"`. |
| JudgeCaption | `10:613` | — | step, title, caption | "Judge mode" chip, "Step N of 11", title, "What's happening", caption, progress, and Skip tour, replay, Back and Next. Step 11 says "Finish tour". |

**Wallet**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| RoundAction | `28:330` | Tone: Glass, Primary | label, icon *slot* | Glass is the liquid-glass round button. Primary is the white disc for the action that needs your mind. |
| TokenAvatar | `28:838` | Asset: XLM, USDC | — | Glyphs are in `packages/ui/icons/assets/`. |
| AssetRow | `28:839` | — | asset, sub, amount, fiat | Amounts use tabular numerals. |

**Signal kit** (used by Approve, Onboarding and Restore)

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| StepNode | `45:446` | State: Done, Current, Upcoming | label | Done is a solid dot, Current a live ring and Upcoming a hollow dot. |
| StepConnector | `45:453` | State: Done, Upcoming | — | Done draws a calm signal trace; Upcoming is a dashed hairline. It stretches to fill. |
| Stepper/Approve | `45:603` | Step: Intent, Presence, Blink, Sign, Submit, Complete | — | |
| Stepper/Onboarding | `45:813` | Step: Source, Signal, Learn, Recovery, Passkey, Account, Complete | — | |
| Mindprint | `46:759` | State: Idle, Presence, Blink, Learning, Signing, Matched, Flatline | value, caption | Four rings, one per electrode: TP9, TP10, AF7 and AF8 from the inside out, each traced by its own signal. It tells the story without colour or glow. Outside MOCK there are no raw samples, so shape the rings from `eeg.bands`. |
| IntentSummary | `47:653` | — | amount, asset, fiat, toName, toAddress, fromAddress, balanceAfter, limit | The payment ticket: amount, route, balance after, and where the payment lands on today's limit. The notch is the tear line. |
| IntentSummary/Compact | `144:2295` | — | as IntentSummary | The 358 px phone layout. In code, one component switches to it below 480 px. |
| FactorTile | `47:735` | State: Required, Verified, Not needed | title, sub, icon *slot* | Not needed is dashed and dimmed. |
| LedgerStrip | `47:736` | — | — | Stellar closes a ledger about every 5 s; it shows the payment riding in the closing one. |
| MatchTrace | `51:771` | — | — | The last 12 match windows against the threshold. Filled is above, hollow is below, and a ring marks now. |
| BlinkWindow | `51:797` | — | — | The frontal channels over the challenge window. Blinks are spikes, and dashed is time still to come. Outside MOCK, show the challenge `pattern` and the deadline without the trace. |
| DetailRow | `51:842` | Value: Text, Mono | label, value, showAction *bool*, action *slot* | Hairline below. Mono for hashes and numbers; the optional action is copy or open. |

**Approve modal**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| ApproveModal | `52:1454` | Step: Intent, Presence, Blink, Sign, Submit, Sent, Refused | — | 968 × 640, the split ceremony ([5.3](#53-overlays)). Esc does nothing while signing. |

**Onboarding kit**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| OptionCard | `58:1159` | State: Selected, Default | title, description, meta, icon *slot* | A radio card: `role="radio"` in a radiogroup. |
| ProgressRow | `58:1186` | State: Done, Current, Upcoming | title, sub, meta, showSub *bool* | A task or on-chain step. Current shows a progress hairline. |
| Electrode | `58:1196` | State: Good, Fair, Off | — | Fair is hollow with a dashed ring: adjust it. |
| HeadMap | `58:1197` | — | — | Top view of the four Muse S sensors: AF7 and AF8 on the forehead, TP9 and TP10 behind the ears. |
| SignalPreview | `59:1151` | — | — | Recorded-subject preview with a playhead. |
| RecoveryKit | `59:1167` | — | — | The kit as an object: an encrypted blob and a manifest of what is and isn't inside. The brain signal is never inside. |
| AccountCard | `59:1193` | — | address, balance | The smart account as an object. |
| SensorRow | `60:1196` | State: Good, Fair, Off | name, location, value | |
| CheckRow | `60:1206` | State: Checked, Unchecked | label | A checkbox. |
| ActionRow | `60:1207` | — | title, sub, icon *slot* | The whole row is the target. |

**Send kit**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| Avatar | `73:1170` | — | initial | One neutral style for everyone; never a colour per person. |
| AmountChip | `73:1176` | State: Default, Selected | label | 10, 25, 50, Max. |
| AssetSwitch | `73:1195` | Value: XLM, USDC | — | A two-segment toggle. |
| ContactRow | `73:1214` | State: Default, Selected | name, address | |
| RecipientField | `73:1251` | State: Empty, Contact, Invalid, New address | name, address, placeholder, value | A new address shows the full address with a small "Valid" mark. |
| AmountInput | `74:1188` | — | amount, asset, fiat | Sits on the light, without a panel. |
| AmountGauge | `74:1262` | Fit: Mind only, Passkey, Over limit | left, tickLabel | Where this payment lands in today's limit. The gap in the track marks the passkey threshold. |

**Attack kit**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| Checkpoint | `79:1243` | State: Idle, Passed, Active, Blocked, Skipped | label, value, showValue *bool*, icon *slot* | Blocked is the solid white disc: the attack stopped there. |
| PathLink | `79:1250` | State: On, Off, Skipped | — | |
| DefensePath | `79:1251` | — | — | The same five checkpoints for every attack: Sensor, Identity, Liveness, Key, Account. |
| AttackRow | `80:1324` | Result: Not run, Running, Blocked, Got through · State: Default, Selected | title, icon *slot* | Only "Got through" uses colour. |
| AttackStep | `80:1353` | Status: Passed, Running, Blocked, Got through | time, text, detail | One `attack.step`: time since the start, a mark, what happened, and the measured detail in mono. |
| AttackVerdict | `80:1380` | Result: Blocked, Got through | title, why, proof, showLink *bool* | The outcome: where the attack stopped, why, and the proof (a local check, or a testnet hash with an explorer link). |

**Presence kit**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| ElectrodeRow | `89:1296` | — | — | The four Electrodes in a row. In replay, label TP9 and TP10 as proxies. |
| UnlockPath | `89:1317` | — | — | Signal → You → Blink, in the Checkpoint language. |
| PresencePanel | `89:1650` | State: Locked, Checking, Blink, Present, Weak | — | Opens from the PresencePill ([5.3](#53-overlays)). Present and Weak offer "Lock now". |

**Transparency kit**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| EvidenceRow | `93:1530` | — | name, detail, owner, others, everyTime | One cross-month result. The ring is owner checks passed, the ticks are other people let in, and the dots are owners who passed every time. |
| CostBars | `93:1565` | — | — | ML-DSA-44 against Ed25519 verify cost. |
| TruthRow | `93:1625` | Size: Compact, Regular · Kind: Real, Replayed, Simulated, Scripted, Planned | part, note | One row of "What's real". The status is a word and an icon, not colour coding. |
| LimitItem | `93:1626` | — | text | One known limitation in plain words. |
| IntervalChart | `93:1631` | — | — | **Don't ship it.** Its values are placeholders until it is bound to real data ([9.12](#9-open-questions-and-known-gaps)). |
| ChartLegend | `93:1676` | — | — | |

**Control kit**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| SignerRow | `97:1565` | State: Active, Planned | name, detail, icon *slot* | Planned has a dashed orb and ring. |
| AgentEvent | `97:1587` | State: Waiting, Paid, Denied | time, text, amount | From `/agent/*` and `agent.request`. |
| EscalationCard | `150:2329` | Size: Regular, Compact | title, reason | An agent asks to spend over its budget. Compact stacks the actions, Approve first. |

**Restore and Receive kits**

| Component | Figma | Variants | Properties | Notes |
|---|---|---|---|---|
| Stepper/Restore | `109:1747` | Step: Kit, Unlock, Signal, You, Complete | — | |
| TextField | `110:1652` | State: Empty, Focused, Filled, Error | label, value | Secure values show bullets and a Reveal icon button. |
| KitDropZone | `110:1878` | State: Empty, Loaded, Invalid | — | Accepts a dropped file or "Choose file". |
| QRCode | `114:1643` | — | — | Generate it from the account address: 29 × 29 modules, ECC M, with a 4-module quiet zone. The Figma code is only an example. |

**Marketing kit** (see the two marketing specs)

| Component | Figma | Variants | Properties |
|---|---|---|---|
| Hero3D | `119:2237` | Pose: Idle, Left, Right, Blink | — |
| MarketingNav | `124:1751` | State: Top, Scrolled | — |
| NavLink | `124:1651` | State: Default, Hover, Current | label |
| VideoButton | `124:1673` | State: Default, Hover, Focus | label, duration |
| VideoPlayer | `127:2312` | State: Poster, Playing, Paused, Ended | — |
| Toggle | `124:1682` | State: On, Off | label (`role="switch"`, `aria-checked`) |
| SectionHeader | `126:1716` | Size: Section, Page, Compact · Align: Left, Center | index, eyebrow, title, lede, showLede *bool*, showIndex *bool* |
| FeatureCard | `126:1717` | — | title, body, footnote, showFootnote *bool*, icon *slot* |
| StatBlock | `126:1726` | — | value, unit, label, source, showSource *bool*, showUnit *bool* |
| FAQItem | `126:1747` | State: Collapsed, Expanded | question, answer |
| StoryRailItem | `126:1760` | State: Done, Active, Upcoming | index, label |
| CodeBlock | `126:1761` | — | code, language |
| CTABand | `128:2129` | — | title, lede, footnote, showWordmark *bool* |
| Footer | `128:2152` | — | — |
| SignatureMatrix | `128:2206` | Kind: ML-DSA-44, Ed25519 · Fit: Square, Hug | — |
| MenuLink | `155:2316` | — | label |

**Icons.** The Figma file has 62 Solar icons, named `Icon/<name>`. Each is in `packages/ui/icons/solar/<name>.svg`: 24 × 24, stroke 1.5, `currentColor`, with the duotone layer at 50% opacity. Use them at `--size-icon-md` (20) in controls and at `--size-icon-sm` (16) in chips and rows. Icons are always monochrome: `--color-icon-default`, or `--color-icon-muted` when inactive.

**Not for the app:** Stepper and StepperItem (legacy), ScenarioCard and MetricCard (legacy, with placeholder values), and Table (generic, unused). FlowNode and FlowArrow only draw the flow map.

## 5. Layout

### 5.1 App shell

- **Frame:** 1440 × 900. AppShell is a row with 16 px padding and a 24 px gap, over the Atmosphere.
- **Sidebar:** 232 × 868; it is blur layer 1.
  - The Logo sits at the top.
  - The NavItems (200 × 36) follow in this order: Neural Console, Wallet, Attack Lab, Security, Agent guardrails, Transparency.
  - At the bottom are the "Judge mode" button and the line "noha.network · v0 demo".
- **Content column:** x 272 to 1408, so 1136 wide.
- **TopBar:** 1136 × 56 at y 24, with the title and a one-line subtitle on the left and the ModeChip and PresencePill on the right.
- **Rows:** the first row starts at y 104. Rows and columns are 24 apart.

### 5.2 Grids and panels

- **Main split:** 752 + 24 + 360, two thirds and one third.
  - Neural Console: the left column holds Live EEG (752 × 372), then Band power and Liveness side by side. The right column stacks Match confidence, Presence window and Smart account.
  - Attack Lab reverses the split: the scenario list (360) is on the left and the run (752) on the right.
  - Transparency: Evidence (752) and Cost (360) on top, then What's real (752) and Limits (360).
- **Panels:**
  - A panel is a `GlassPanel` with 24 padding, a 16 gap and radius 24. Its header is an eyebrow over a title.
  - Panels in a row share the row's height.
  - Don't nest panels: inside a panel, separate groups with hairlines (`DetailRow`) and spacing.

### 5.3 Overlays

- **Approve modal:**
  - `ApproveModal`, 968 × 640, radius 28, centred at x 236, y 130.
  - It sits over an opaque scrim: `--color-bg-scrim` plus a backdrop blur of `calc(var(--blur-sm) / 2)`.
  - The Stage on the left (8 px inset, about 384 wide) shows the Mindprint and a live caption. The Panel on the right holds Stepper/Approve, the heading, the 520 px IntentSummary, the FactorTiles, and Cancel and the primary action at the bottom right.
  - Below 1000 px of width, use the bottom sheet ([5.5](#55-phone-390)).
- **Dialogs** (Security reissue and Restore):
  - Built on `Modal`: 560 wide, padding 32, gap 24, radius 28, centred.
  - The page behind stays visible. The scrim is `--color-bg-scrim` at 70% with the same blur.
- **PresencePanel:**
  - 428 wide. It opens from the PresencePill, right-aligned under it with an 8 px gap.
  - Esc or a click outside closes it, and focus moves to the panel title.
- **Toasts:** 400 wide, at the top right of the content column (right edge 1408, top 104), with the newest on top.
- **Judge Mode overlay:**
  - The scrim is `--color-bg-scrim` at 80% opacity over the whole app, with a cut-out for the target.
  - The spotlight is a 2 px `--color-focus-ring` outline at radius 24, drawn 8 px outside the target.
  - `JudgeCaption` is 460 wide, with its bottom 30 px above the viewport bottom. Dock it at the first spot that doesn't cover the spotlight: bottom right (x 948), bottom left at the content column (x 288), then bottom left at the edge (x 24).
  - Step 1 is a centred intro card with no spotlight.
  - When a step includes a modal (steps 6 and 10), the modal stays full size at x 16 and the caption narrows to 408 at x 1000.
  - The toasts in steps 8 and 9 are ordinary toasts, spotlighted.

### 5.4 Widths and heights not drawn

These defaults are not in Figma. Use them until a design says otherwise.

- **Wider than 1440:** the content column stays 1136 wide, centred in the space right of the sidebar. The light fills the window.
- **1024 to 1439:** keep the two-to-one split, made fluid with `minmax(0, 2fr) minmax(320px, 1fr)` and 24 px gaps.
- **768 to 1023:** stack the columns, main panel first.
- **Under 768:** use the phone layout ([5.5](#55-phone-390)).
- **Shorter than 900:** the content column scrolls, and the sidebar and TopBar stay put.

### 5.5 Phone (390)

- **Tab bar:**
  - Under 768 px, the sidebar becomes a floating tab bar: 64 tall, 16 px from the sides and 24 px from the bottom.
  - It has five tabs in the desktop order: Console, Wallet, Attacks, Security, More. More holds Agent guardrails, Transparency and Judge mode.
  - The active tab is white and the others tertiary. Use the liquid-glass capsule from the Wallet frame with the five tabs from the Console frame. The Wallet frame shows an older four-tab version, which the Console frame's set replaces.
- **Console** (`17:4079`):
  - 24 px top padding and 16 px at the sides.
  - A 32 px header holds the logo and the ModeChip, followed by a full-width PresencePill.
  - Full-width panels (358 wide) sit 16 apart: Live EEG, Match and Heartbeat.
  - The last item is a full-width primary button, "Send with your mind".
- **Wallet** (`32:3485`): 48 px top padding and 20 px at the sides. It shows the balance, the RoundActions and a presence capsule, then a bottom sheet with tabs and AssetRows.
- **Approve sheet** (`145:562`, `145:724`, `145:804`):
  - A 390 × 704 sheet from y 140 with a 28 px top radius, padding 10/16/34/16, and a 36 × 4 grabber.
  - It stacks Stepper/Approve (288) with Close, the heading, IntentSummary/Compact (358), the FactorTiles, and full-width actions with the primary first.
  - The other steps reuse the sheet and put the Stage content (Mindprint, MatchTrace, BlinkWindow) in its body.
- **Marketing:** see the Phone section of [landing.md](screens/landing.md).

### 5.6 Marketing

- **Layout:** content is 1200 wide at 1440. The page hero has 120 px above and 96 px below. Sections have 96 px above and below, with 48 px between the header and the content.
- **Chrome:** the nav is 88 tall and the footer 372.
- **Details:** see [landing.md](screens/landing.md) and [marketing-pages.md](screens/marketing-pages.md).

## 6. What the PNGs don't show

### 6.1 Interaction states

These are drawn as variants, so use them:
- Button: Hover, Pressed, Focus and Disabled.
- IconButton: Hover, Focus and Disabled.
- NavItem: Hover and Active. NavLink: Hover and Current.
- VideoButton: Hover and Focus.
- Selected states: OptionCard, AmountChip, ContactRow, AttackRow and AssetSwitch.
- TextField: Focused, Filled and Error.
- CheckRow, Toggle, FAQItem, MarketingNav and KitDropZone.

Here is what the drawn states do:

| Control | Hover | Pressed | Focus | Disabled |
|---|---|---|---|---|
| Button Primary | as Default ([9.13](#9-open-questions-and-known-gaps)) | `--color-accent-primary-strong` | `--shadow-focus-ring` | 40% opacity |
| Button Secondary | `--color-glass-border-strong` fill | as Hover | `--color-glass-tint` fill, strong border and ring | 40% opacity |
| Button Ghost | `--color-glass-hover` fill | `--color-accent-subtle` fill | ring | 40% opacity |
| NavItem | `--color-glass-hover` fill | — | ring | — |
| NavItem Active | `--color-accent-subtle` fill with an `--color-accent-subtle-border` hairline | | | |

For anything else that is interactive (rows, cards, links, tabs):
- **Hover:** a `--color-glass-hover` fill under the row or card, over `--duration-fast` with `--ease-out-soft`. Text links underline. Touch devices get no hover.
- **Focus-visible:** `--shadow-focus-ring` on the element's own radius. Never remove an outline without replacing it.
- **Pressed:** the hover fill, plus `scale(0.98)` with the `snappy` spring.
- **Disabled:** 40% opacity, no hover, not focusable.
  - When state blocks an action (locked, replay, over the limit), keep it visible and disabled, with the reason in words next to it.
  - For example: "Put your headset on to send" (Send 6 Locked).
- **Selected:** a brighter hairline (`--color-glass-border-strong`), never a colour fill.

### 6.2 Loading, empty, error and locked

Every screen has all four states. Where Figma has no dedicated frame, use `EmptyState` inside the affected panel, never over the whole screen. `EmptyState` covers these kinds:

| Kind | Content |
|---|---|
| Loading | "Loading…": a skeleton shimmer in the panel's shape, static under reduced motion. |
| Empty | Title, message and one action. |
| Error | What happened, what to do, and **Retry**. |
| Locked | "Locked · Put your headset on to continue. Spending stops when the heartbeat window ends." with "How presence works". |

| Screen | Loading | Empty | Error | Locked |
|---|---|---|---|---|
| Neural Console | Acquiring (`17:3196`): the match shows "Not yet · Starts after a steady match" and the ring is Pending. | Not possible: with no source, go to onboarding step 2. | Engine offline (`17:3768`): "Couldn't reach the neural engine" with Retry. | Locked (`17:2573`). See [9.7](#9-open-questions-and-known-gaps) for the countdown. |
| Presence panel | Checking signal (`90:7218`) | — | Signal weak (`90:7308`) | Locked (`90:7187`) |
| Onboarding | Step 2 shows "Searching…" for the headset; step 7 shows progress rows. | — | 3b Sensors off, 4b Signal dropped (Pause and Resume), 7b Account not created (Try again) | — |
| Restore | KitDropZone Loaded | KitDropZone Empty | 3 Wrong passphrase; 7 Not verified ("Several misses in a row start a short cooldown.") | — |
| Wallet | Skeletons in Holdings and Recent activity | Wallet / Empty (`116:12910`) | EmptyState Error in the failing panel | Balances stay readable. The presence capsule says spending is locked, and Send leads to Send 6 Locked. |
| Send | — | RecipientField Empty | 3 Invalid address; 5 Over limit | 6 Locked (`77:6613`) |
| Approve | 5 Submit is the wait. | — | 7 Refused (`13:2463`): the reason, "Your funds · Not moved" and Try again. Signing or submit failures use this frame too, with their own reason. | It opens only when present. If presence drops mid-flow, go to Refused with the reason. |
| Attack Lab | 2 Running | 1 Overview, nothing run yet | 6 Run failed (`117:13587`) | — |
| Transparency | Skeletons per panel | 2 Not measured yet (`117:14190`), in MOCK | EmptyState Error per panel. A missing or invalid evidence archive has no outcome: show "No outcome", never zero. | — |
| Security | Skeletons per panel | — | EmptyState Error. A reissue error returns to the step that failed. | "Reissue credential" is disabled with "Put your headset on to reissue". |
| Agent guardrails | Skeletons per panel | 3 No agent yet (`117:14607`) | EmptyState Error | Approve on an escalation is disabled with "Put your headset on to approve". |

Transient failures use an Error toast, for example "Transaction failed · Heartbeat window expired · retry". Flow-stopping failures use the flow's own error frame.

### 6.3 LIVE, REPLAYED and MOCK

The ModeChip shows the mode on every screen. Each mode changes what the screens may show. The platform requests are in `docs/agents/REQUESTS.md`.

| | MOCK | REPLAYED | LIVE |
|---|---|---|---|
| ModeChip | "Mock · Testnet", dashed | "Replay · Testnet" | "Live · Testnet" |
| Source | The mock server's synthetic traffic | Public lab recordings played through the engine | Your own Muse S |
| EEG traces | Draw from `eeg.frame`. | There is no `eeg.frame` (request 002). Each EEGTrace keeps its contact state but draws only its flat baseline. Say once, under the four rows, "Raw signal isn't available in replay". Band power comes from `eeg.bands`. Contact is heuristic `eeg.quality`, and TP9 and TP10 are labelled as proxies. | No `eeg.frame` either: the engine sends display samples only for synthetic data. Draw the baselines as in REPLAYED, with "Raw signal isn't shown for live recordings". Band power and contact come from `eeg.bands` and `eeg.quality`. |
| Match and blink | Synthetic, so add the "Simulated" Chip. | If match or authentication data is missing, show "Unavailable", never a made-up value (request 002). Show the optional `auth.trial` as a separate local trial with a simulated blink response, and count repeated events with the same `finishedAt` as one result (request 003). | Real. Add "Simulated" only where `liveness.result` says so. |
| Presence and payment controls | Work against the mock | **Disabled**, with the reason "Not available in replay" (request 003) | Work on testnet |
| Heartbeat and chain | Mock values | "Unavailable" where missing (request 002) | Stellar testnet |
| Transparency | 2 Not measured yet | See below | Same as REPLAYED |

In REPLAYED and LIVE, Transparency follows requests 003 to 005:
- Keep the historical cross-day counts separate from the current replay. Include enrollment failures, verified other-person attempts, the lab-cap source, and how many people were verified every time.
- Label the `/metrics` held-out aggregate rates separately from the `auth.trial` result.
- Read archived controls and metrics through `apps/web/src/lib/evidence.ts`. Label positive steps and historical receipts, and keep the initial and site-adjusted studies distinct.

The Figma app screens are drawn in REPLAYED but show live traces and enabled payment controls, to tell the whole story in one pass. In code, the table above wins. Mindprint and BlinkWindow are also drawn from raw samples, so outside MOCK they follow their notes in [section 4](#4-components).

### 6.4 Protocol data to component states

Read data through the hooks in `apps/web/src/lib`. The types are in `@noha/protocol`:
- Timestamps are Unix milliseconds, except `windowSeconds`.
- Amounts are decimal strings, so format them without converting to floating point.
- Optional fields can be missing or null. Show "Unavailable", never a zero or a guess.

| Data | Drives |
|---|---|
| `system.mode` `mode` | ModeChip: `mock` is MOCK, `replay` REPLAYED and `live` LIVE. |
| `presence.state` `state` | PresencePill, PresencePanel and the light ([2](#2-tokens)). |
| `eeg.quality` `perChannel` | EEGTrace Contact, Electrode and SensorRow. Use the engine's cut-offs if it publishes them. Otherwise, for a 0–1 score, Good is 0.7 or more, Off is under 0.3, and Fair (Poor on EEGTrace) is in between. |
| `auth.score` | ConfidenceRing: `decision` picks Pending, Accept or Reject, and `confidence` shows as a percentage. |
| `chain.heartbeat` | HeartbeatPulse and the presence window. The window ends at `lastAt + windowSeconds × 1000`. Healthy while more than 25% of the window is left, then Expiring, then Expired. |
| `chain.tx` `status` | TxRow: `built`, `signed` and `submitted` are Pending, `success` is Success and `failed` is Failed, with `error`. In the ApproveModal, `signed` is the Sign step, `submitted` Submit, `success` Sent and `failed` Refused. |
| `liveness.challenge`, `liveness.result` | The Blink step: `pattern` and `deadline` set the prompt and the countdown. `passed: false` goes to Refused, and `simulated: true` adds the Simulated chip. |
| `Built` `requiredFactors` | FactorTile: listed factors are Required and the rest Not needed. |
| `Enrollment` | Onboarding 4: `collecting` shows `progress`, and `enrolled` moves on. |
| `Health` | `engine: false` shows Engine offline. `chain: false` disables chain actions with "Can't reach Stellar testnet", which Figma doesn't draw. |
| `attack.step` `scenario` | AttackRow: `impostor` is Impostor, `replay` Replayed EEG, `synthetic` Synthetic EEG, `edited` Edited signal, `stolen_device` Stolen device, `helper_leak` Helper data leak, `forged_signature` Forged signature, `signature_replay` Signature replay, `stale_heartbeat` Stale heartbeat and `fee_payer` Quantum break. |
| `attack.step` `status` | AttackStep: `running` is Running, `accepted` Passed and `blocked` Blocked. A run with a blocked step is Blocked. A run that ends without one is Got through, and its last step shows Got through. `error` shows 6 Run failed. |
| `Metrics` `measurements` | Transparency. Rates and interval bounds are fractions, so show them as percentages. |

### 6.5 Motion

- **Springs:**
  - Use `snappy` for micro-interactions (hover, press, toggles), under 200 ms.
  - Use `gentle` for data: the ring arc, bars, toasts, FAQ chevrons, and the spotlight moving between tour steps.
  - Use `hero` for the presence change: LOCKED ↔ PRESENT on the PresencePill, with the light cross-fading to the new state.
- **Signal:**
  - EEG traces scroll on canvas at 60 fps over a 4 s window.
  - The HeartbeatPulse orb pulses once per confirmed heartbeat, and its countdown ticks every second.
- **Steppers:** when a step completes, its StepConnector draws its signal trace over `--duration-slow`.
- **Mindprint:** the rings come from the live signal, one per channel. Blink bulges the two front rings, and Flatline is flat.
- **Toasts:** they spring in from the top with `gentle`.
- **Judge Mode:** the spotlight moves and resizes with `gentle`, and the caption text cross-fades over `--duration-fast`.
- **Marketing:**
  - Reveals use opacity and a 12 px rise with `gentle`.
  - The nav turns into the glass capsule after 24 px of scroll, over 160 ms.
  - Video controls hide after 2.5 s without pointer movement.
  - The Home spec gives each section's motion.

### 6.6 Reduced motion

Under `prefers-reduced-motion: reduce`, motion stops and information stays:
- Durations are already 0 in `tokens.css`. Springs jump to their end values.
- The light and the grain are static. State changes swap the light without a fade.
- EEG traces redraw their window in place once a second instead of scrolling.
- The HeartbeatPulse shows a static ring, and the countdown still updates.
- Skeletons don't shimmer.
- The tour spotlight jumps instead of moving.
- On the marketing site there is no pinning and no scroll-scrubbed timeline. Every section shows its settled frame, and Hero3D shows its Idle poster.

### 6.7 Accessibility

- **Live regions:**
  - Announce presence changes politely, for example "Locked: headset removed".
  - Toasts are polite, except Error, which is assertive.
  - The JudgeCaption text is polite.
- **Dialogs:**
  - Dialogs trap focus, close with Esc and return focus to their trigger.
  - Esc does nothing while signing.
  - The video player's keys are in [landing.md](screens/landing.md).
- **Keyboard:**
  - Everything is reachable by keyboard.
  - In Judge Mode, → goes to the next step, ← back, R replays and Esc skips.
  - FAQ items are buttons with `aria-expanded`.
  - Option cards form a radiogroup.
- **ARIA:**
  - `aria-current="page"` on the active NavItem and `aria-current="step"` on the current step.
  - TourProgress is a progressbar.
  - Toggle is a `switch`.
  - Every IconButton has an `aria-label`.
- **Contrast:** measure it over the brightest point of the light.
  - On panels, every text level passes AA. Tertiary text is the lowest, at 6.5:1.
  - Straight on the light, text fails sooner. At the ember core (CHALLENGE), primary text is 3.9:1 and secondary 2.4:1.
  - So only large primary text (24 px, or 19 px bold) sits directly on the light. Put smaller text on a panel, and if glass fails anywhere, switch to the Solid surface.
- **Meaning:** no state is shown by colour alone.

### 6.8 Performance

- Stack at most three blur layers: panels and sidebar (1), a modal (2), toasts (3). Don't blur list rows.
- Draw signals on canvas. No chart library may re-render the DOM per frame.
- Lazy-load WebGL (liquid glass, the hero) and fall back to CSS or a static image when the GPU is weak.
- Animate only `transform` and `opacity`.

## 7. Copy

### 7.1 Rules

- **Case:** use sentence case everywhere. Protocol states appear in words: "Locked", "Present".
- **Brevity:** one idea per card, with no explainer paragraphs inside data cards.
- **Units:** put a space before the unit ("72 s", "25 XLM", "2,420 B"). Wallet amounts have two decimals and thousands separators ("1,240.00 XLM").
- **Planned work:** features that aren't built say "Planned": the passkey, the guardian and on-chain agent rules.
- **Claims:** claims cover only what the platform does today. Numbers come only from the sources in [section 8](#8-example-data), and zero observed is never zero risk.
- **Testnet:** chain actions name the network ("Confirmed on testnet", "Sends to Stellar testnet").
- **Errors:** say what happened and what to do: "Couldn't reach the neural engine · Check that make demo is running, then retry."
- **Marketing:** the call to action is always **"Get started"**, and the video button says "Play video · 2 min".
- **Name:** Noha (نُهى) is Arabic for mind or intellect.

### 7.2 App shell and shared parts

- **Sidebar:** Neural Console · Wallet · Attack Lab · Security · Agent guardrails · Transparency · Judge mode · "noha.network · v0 demo".
- **TopBar titles and subtitles:**

  | Title | Subtitle |
  |---|---|
  | Neural Console | Your brain signal, identity match and on-chain presence, live. |
  | Wallet | A quantum-safe smart account that only spends while you are present. |
  | Activity (Wallet history) | Every payment from CBQ7…M2XA, with its proof |
  | Attack Lab | Ten ways to break in, run one at a time. |
  | Security | Signers, rules and recovery for CBQ7…M2XA |
  | Agent guardrails | Your agent spends within these rules. Above them, it asks your mind. |
  | Transparency | What's measured, what's replayed, what isn't proven yet. |

- **PresencePill:**

  | State | Text |
  |---|---|
  | LOCKED | Locked · Headset removed |
  | ACQUIRING | Acquiring · Reading your signal… |
  | CHALLENGE | Challenge · Blink twice to confirm |
  | PRESENT | Present · It's you · heartbeat live |
  | DEGRADED | Degraded · Weak contact on TP10 |

  The second line comes from `reason`:
  - `headset_off` is "Headset removed".
  - `poor_contact` is "Weak contact on" plus the weakest channel in `eeg.quality`.
  - `no_signal` is "No signal", `mismatch` "Signal doesn't match" and `challenge_failed` "Blink challenge failed". Figma doesn't draw these three.

  With no reason, use the line in the table. The CHALLENGE line follows the `liveness.challenge` `pattern`. Announce each change as the state and the reason, for example "Locked: headset removed".
- **Toast examples:**
  - Heartbeat confirmed · Ledger … · hash
  - Payment sent · 25.00 XLM to GBX4…K4Q · testnet
  - Weak signal · Adjust the headband on TP10
  - Transaction failed · Heartbeat window expired · retry
- **Onboarding and Restore** have their own header instead of the shell: the Logo, the stepper and the ModeChip.

### 7.3 App screens

Strings are in reading order, separated by ·. A string already shown in an earlier frame of the same flow is left out, and example values are data.

**Onboarding**
- **1 Welcome:** Noha · Arabic for mind, intellect · noha.network · Welcome · Your mind is the key. · Noha is a Stellar account you unlock with your brain signal. A headset proves it's you, and that you're here. Then a post-quantum key signs for you. · Unlocks with your brain signal · A short EEG reading, checked on this device. · Stops when you leave · Take the headset off and spending stops within 90 s. · Safe against quantum computers · Every payment is signed with ML-DSA, a post-quantum scheme. · Watch the judge tour · Restore account · Get started
- **2 Signal source:** Source · Signal · Learn · Recovery · Passkey · Account (stepper) · Signal source · 00:42 / 03:00 · loop · Subject S07 · recorded session · 4 channels · 256 Hz · 3 min loop · Step 1 of 6 · Choose a signal source · Try Noha in a minute with a recorded subject, or connect your own headset. · Replay a recorded subject · Subject S07 from a public EEG dataset. No hardware needed. · Ready · Muse S headset · Connect over Bluetooth. Works with Muse S Athena. · Searching… · Back · Continue
- **3 Signal check:** Signal check · Live contact · Front · 3 of 4 sensors good · TP10 · behind your right ear · Step 2 of 6 · Check the signal · Sit still and relax your face. Each sensor needs good contact with your skin. · Left forehead · Good · Right forehead · Behind left ear · Behind right ear · Adjust · Move the band a little higher behind your right ear.
- **3b Sensors off:** 2 of 4 sensors good · TP9 and TP10 · behind your ears · No contact · Wet the sensors behind your ears and press the band closer.
- **4 Learn your signal:** Learning · Learning your signal · Recording your signal · Quality good · 4 of 4 sensors · Step 3 of 6 · Learn your signal · Four short tasks, about two minutes. Noha learns what your brain signal looks like. The raw signal never leaves this device. · Eyes open, relax · Look at the dot · Eyes closed · Breathe slowly · Count backwards · From 100, in sevens ([9.5](#9-open-questions-and-known-gaps)) · 0:14 left · Blink on cue · Twice, when the ring pulses · Pause
- **4b Signal dropped:** Paused · Signal lost · TP10 came off · progress kept · Put the band back on to continue · Resume
- **5 Recovery kit:** Recovery kit · Encrypted · noha-recovery-kit · Signal template · Not included · Saved · Your kit, not your mind · The brain-signal template is never included · Step 4 of 6 · Save your recovery kit · If you lose the headset or your signal changes, this kit can restore your account. · noha-recovery-kit.json · Encrypted with your passphrase · Download · I saved my kit somewhere safe · Keep it somewhere other than this device.
- **6 Passkey (planned):** Second factor · Over 100 XLM · Two keys for large payments · Your mind, plus a passkey above 100 XLM · Step 5 of 6 · Add a passkey · For payments over 100 XLM, Noha asks for a passkey as well as your mind. The passkey stays on your device. · Your mind · Presence + blink · Verified · Required · Your limits · Daily limit · Passkey needed · Agent budget · 50 XLM a payment · Skip for now · Add passkey
- **7 Create account:** Your account · Stellar testnet · Quantum-safe · ML-DSA · Smart account · Balance · Presence required · Soroban smart account · Bound to your mind key, limits and presence · Step 6 of 6 · Create your account · Noha deploys a smart account on Stellar and binds it to your mind key, your limits and your presence. · Deploy account contract · Register your mind key · ML-DSA-44 public key · Set your limits · 200 XLM a day · passkey over 100 · First presence heartbeat · Opens your 90 s window · Ledger …
- **7b Account not created:** Failed · The first heartbeat didn’t reach testnet. Your account is safe. Try again. · Try again
- **8 You're in:** Present · Window 90 s · You're present · Next heartbeat in 12 s · All set · You're in. · Your account is live with 1,240 XLM of testnet funds. It only spends while you are here. · Try this first · Send a payment · Approve it with your mind · Take the headset off · Watch spending stop · Try to break it · Impostors, replays and a quantum break · Open the console

**Restore**
- **1 Load kit:** Kit · Unlock · You · Not loaded · Your kit, then your mind · The kit alone can't unlock your account · Restore · step 1 of 4 · Restore your account · Load the recovery kit you saved at setup. You'll open it with its passphrase, then with your mind. · Drop your recovery kit · Choose file
- **2 Unlock kit:** Kit loaded · Account CBQ7…M2XA · saved 16 Dec · Step 2 of 4 · Unlock your kit · Enter the passphrase you chose when you saved it. · Encrypted · Kit passphrase · Unlock kit
- **3 Wrong passphrase:** Still locked · That passphrase doesn't open this kit
- **4 Put on your headset:** 4 of 4 sensors good · Ready to check it’s you · Step 3 of 4 · Put on your headset · Your kit is open. Noha now needs a clean signal to check it’s you.
- **5 Prove it's you:** Checking · 1.4 s left · Blink twice · Hold still · Step 4 of 4 · Prove it’s you · The restored key only opens for the signal that made it. Hold still, then blink when asked. · Blink · Frontal signal · AF7 + AF8 · Blink 1 of 2 · Detected · Time left · Pattern · Cancel
- **6 Account restored:** Restored · It’s you · Signer matches the account · Account restored · The recovered signer matches your account. You’re unlocked on this device. · Signer · ML-DSA-44 · matches · Credential · Presence · Unlocked · heartbeat sent · Open Neural Console
- **7 Not verified:** No match · Not verified · Your kit is still safe · We couldn’t verify it’s you · Your signal didn’t match this kit. Check the sensors, sit still and try again. · Several misses in a row start a short cooldown.

**Neural Console and presence**
- **Present:** Neural signal · Live EEG · 4 electrodes · 256 Hz · 4 s window · notch 50 Hz · Subject S07 · Band power · Relative power · mean · δ Delta · θ Theta · α Alpha · β Beta · γ Gamma · Liveness · Blink challenge · Blink twice · when the ring pulses · 3.2 s left · 2 of 2 blinks · pattern … · Match confidence · Accepted · 12 windows · threshold 0.80 · Presence window · Expires in · Last beat 18 s ago · −5 min · now · Smart account · Quantum-safe account · Send
- **Acquiring:** Not yet · Starts after a steady match · Pending
- **Engine offline:** Couldn't reach the neural engine · Check that make demo is running, then retry. · Retry
- **Locked:** No contact · Waiting for signal · Put the headset back on to unlock · No signal · headset off · Expired · Spending paused · Last beat 104 s ago · Locked: headset removed · Spending stops in 72 s
- **Presence panel:**
  - Locked · Headset removed · spending stopped · Signal · You · Blink · Last heartbeat · 104 s ago · Unlock
  - Checking signal · Hold still, eyes open
  - Blink twice, then once · 3.2 s left
  - Present · It's you · spending on · Lock now
  - Signal weak · Adjust the headset · Adjust the right ear sensor · Last beat 81 s ago
  - The blocked send underneath reads "Put your headset on to send" or "Finish unlocking to send".

**Wallet and send**
- **Wallet:** Quantum-safe account · Send · Receive · Agent · History · Presence · Spending unlocked · Expires in · Last beat 18 s ago · Holdings · Assets · Stellar Lumens · XLM · native · USD Coin · USDC · Circle · On-chain · Recent activity · Sent to GBX4…K4Q · Agent paid ShopBot · in budget · Spend refused · heartbeat expired · Guardrails · Limits · Spent today · 46 of 200 XLM · Agent budget · 12 of 50 XLM · Passkey required above · 100 XLM · Heartbeat window
- **Empty:** No assets yet · Receive XLM to fund your account. · Receive XLM · No activity yet · Payments show up here with their proofs.
- **History:** All · Sent · Received · Refused · Today · Yesterday · Sent to Leo · Submitting · Sent to Ada · Confirmed · Failed · Agent paid Northwind Air · Received USDC · testnet faucet · Received XLM · Friendbot
- **Receive:** Receive to your account · Stellar testnet · XLM and USDC · Testnet only. Mainnet funds sent here can’t be recovered. · Done · Copy address
- **Transaction:** Sent · 25.00 XLM to Ada · Confirmed on testnet · From · Signed with · ML-DSA-44 · 2,420 B · Heartbeat 18 s old · Daily cap after · 71 of 200 XLM · Ledger · Transaction · Network fee · Paid by the fee payer · View on explorer
- **Send:** You send · XLM · USDC · Max · To · Approve with your mind · 154 XLM left today · Passkey above 100 · Cancel · Review · Contacts · Recent
  - New address: Valid
  - Invalid: Invalid
  - Passkey: Approve with your mind and passkey
  - Over limit: Over today's limit
  - Locked: Put your headset on to send

**Approve with your mind**
- **1 Intent:** Approve with your mind · Signal steady · 4 of 4 electrodes · good contact · Intent · Presence · Blink · Sign · Submit · Send 25 XLM to Ada? · Check the details. Your mind approves it next. · Your account · Balance after · Daily limit · Your mind · Presence + blink · Required · Passkey · Over 100 XLM · Not needed · Cancel · Approve with your mind
- **2 Presence:** Hold still · Matching your signal · need 80 · Noha is matching your brain signal to the one you enrolled. Relax your face and look ahead. · Match confidence · last 12 windows · Above threshold · 6 of 12 · Contact · 4 of 4 · Hold still
- **3 Blink:** Blinks · When the outer ring pulses · A live challenge proves it is you, right now, and not a recording of you. · Frontal signal · AF7 + AF8 · Blink 1 of 2 · Detected · Time left · Pattern
- **4 Sign:** Signing · Post-quantum key · in memory 0.8 s · Signing with your mind key · Your signal unlocked a post-quantum key for this one payment. It signs, then it is wiped. · Signature · Algorithm · ML-DSA-44 · FIPS 204 · Signs · Size · 2,420 bytes · Key · Wiped after signing
- **5 Submit:** Your part is done · Verified and signed on this device · Sending to Stellar · The network closes a ledger about every five seconds. Yours is in the one closing now. · closed · Yours · next · Transaction · Network fee · Presence heartbeat · Fresh · 72 s left
- **6 Sent:** Done · Approved by your mind · Sent to Ada · Approved by your mind in 6.2 seconds. Ada can spend it now. · To · Ledger · Approved with · Your mind · presence + blink · View on explorer
- **7 Refused:** No presence · Last heartbeat 104 s ago · Not sent · Your account only spends while it can see you. Put the headset back on and try again. · Presence heartbeat expired · The last heartbeat landed 104 s ago. Spending needs one from the last 90 s. · Your funds · Not moved · Balance · Rule · Presence required · Close · Try again

**Attack Lab**
- **Scenarios:** 10 attacks, in three groups.
  - Your mind: Impostor, Replayed EEG, Synthetic EEG, Edited signal.
  - Your key: Stolen device, Helper data leak.
  - The chain: Forged signature, Signature replay, Stale heartbeat, Quantum break.
  - Results read Not run, Running, Blocked or Got through.
- **1 Overview:** Your mind · 2 of 10 · A recording of your brain signal is played back to the engine. · Run attack · Sensor · Identity · Liveness · Key · Account · Steps · Run it to watch each check.
- **2 Running:** Running · waiting · Recording played into the sensor · Identity matched three windows in a row · Blink challenge issued for this payment · Waiting for the blink
- **3 Blocked:** Run again · Next attack · No blink before the deadline · Key stayed sealed, nothing signed · Blocked at liveness · A recording can't answer a new blink pattern before its deadline. · Proof
- **4 Blocked on chain:** A payment signed with a key that isn’t the account’s. · Attacker builds a 25 XLM payment · Signs it with a random ML-DSA-44 key · Sends it to Stellar testnet · via fee payer · Contract checks the signature · invalid · Payment rejected, nothing moved · Blocked on chain · The account only accepts signatures from its committed ML-DSA-44 key.
- **5 Got through, capped:** Someone else wears the headset and tries to pay. · Another person puts on the headset · Identity matched the wrong person · false match · They answered the blink challenge · Key unsealed, payment signed · The daily cap still applied · Got through, within the cap · Another person matched. A month apart, this happened 1 in 675 tries. The cap limits the loss to 154 XLM today. ([9.6](#9-open-questions-and-known-gaps))
- **6 Run failed:** A generated brain signal shaped like yours. · Couldn’t run this attack · The local engine stopped responding. Nothing was signed. · Try again

**Transparency**
- **1 Overview:**
  - Evidence · 16 people · OpenNeuro ds004148 · A month later
  - Model · Owner passed · Others let in · Passed every time
  - Rows: Four sensors (Held in memory · 3 readings) · Full cap, 61 channels · Four sensors, sealed (Joint model · 5 readings) · Four sensors, sealed (Paired model · 5 readings)
  - Cost · Quantum-safe signatures · the verify cost of Ed25519 · CPU instructions to verify one signature · Signature · Public key
  - Provenance · What's real:
    - EEG signal · Replayed · Public lab recordings, played back
    - Match and blink · Simulated · Illustrative outside live mode
    - Key and signature · Real · BCH recovery and ML-DSA-44, run locally
    - Heartbeat and cap · Real · Enforced by the account contract on testnet
    - Attack Lab · Scripted · Chain attacks link real testnet receipts
    - Quantum break · Simulated · The fee payer's Ed25519 key is treated as broken
    - Passkey and guardian · Planned · Next account version
  - Limits · Not proven yet:
    - Some owners fail to verify a month later
    - The headset itself isn't authenticated
    - Leaked helper data can aid offline guessing
    - Network fees are still signed with Ed25519
    - Small samples can't set a live false-accept rate
- **2 Not measured yet:** Not measured yet · Mock mode has no measurements. Switch to Replay to see the month-apart results.

**Security**
- **1 Overview:**
  - Signers · Who can sign:
    - Your mind · ML-DSA-44 · the account’s only signer · Active
    - Passkey · Above 100 XLM · next account version · Planned
    - Guardian · Restricted recovery · next account version · Planned
    - This account version can't replace its signer.
  - On chain · Rules: Daily cap · Presence window · Asset · XLM only · Recipients · Any, within the cap
  - Credential:
    - Neural credential · Issued · Recovery kit · ML-KEM backup · saved 16 Dec
    - Reissue credential · Save recovery kit
    - Reissue keeps the same signer. Old kits can still unlock it.
  - Recovery: Lost this device? · On the new device, open Noha and choose Restore account. Bring your kit and its passphrase.
- **2 Reissue, confirm:** Reissue credential? · Learn your signal again to make a fresh credential on this device. Your signer stays the same. · You · Learn · Back up · Old recovery kits can still unlock this account. Save a new one after. · About 1 minute · Cancel · Start
- **3 Reissue, learning:** Learn your signal again. Your signer stays the same. · present · of 60 s · Keep still, eyes open
- **4 Reissue, save new kit:** Save a new recovery kit · Your new credential is ready. Lock a kit for it with a passphrase. · learned · noha-recovery-kit-2.json · Kit passphrase · I saved my kit somewhere safe · Done
- **5 Reissued:** Credential reissued · New recovery kit saved · signer unchanged

**Agent guardrails**
- **1 Guardrails:**
  - Waiting · Needs your mind · Northwind Air asks for 86 XLM · Flight change fee · over your 50 XLM agent budget · Deny · Approve with your mind
  - Budget · Per payment · then it asks you · The app enforces these rules. On-chain agent rules are planned.
  - Activity · Today · Northwind Air asked for 86 XLM · Paid ShopBot · groceries · Paid Northwind Air · seat selection · Yesterday · You denied ShopBot
  - Allowlist · Merchants · Add merchant
- **2 Escalation:** Agent request · needs your mind · Let your agent pay 86 XLM? · Flight change fee. It is over your agent’s 50 XLM budget, so it needs your mind.
- **3 No agent yet:** Nothing waiting · Requests over the budget will wait here for your mind. · No agent payments yet · Connect an agent and its payments show up here. · No merchants yet · Agents can only pay merchants you add.

### 7.4 Judge Mode captions

Every caption has the same chrome: "Judge mode" · "Step N of 11" · title · "What's happening" · caption · Skip tour · Back · Next. Step 11 says "Finish tour".

1. **Meet Noha.** Deepfakes copy faces and voices, and quantum computers will forge today's signatures. Noha ties every payment to your live brain signal and a post-quantum key. Anything replayed or simulated is labeled.
2. **Choose a source.** Pick a replay subject from a public EEG dataset, labeled Replay, or connect a live Muse headset. This chip stays on screen the whole time.
3. **Signal check.** Each electrode reports contact quality. Noha won't enroll until contact is good, so a loose headband can't be mistaken for you.
4. **Enroll.** About two minutes of signal teach Noha what yours looks like, on this device. In replay mode enrollment is fast-forwarded, and labeled as such.
5. **Create a quantum-safe account.** Your key is an ML-DSA (post-quantum) signer on a Stellar smart account. The contract address and explorer link are real, on testnet.
6. **Approve a payment with your mind.** Presence plus a blink challenge unlock your key for this one intent. The account signs, submits and returns a transaction hash.
7. **Try to break it.** An impostor is denied, a forged signature fails on-chain, and a simulated quantum break of the fee payer can't move funds.
8. **Take the headset off.** The app locks at once. Heartbeats stop, and within 90 seconds the contract itself refuses everyday spends. The toast reads "Everyday spend refused on-chain · Heartbeat window expired 12 s ago".
9. **Reissue your credential.** Learn your signal again for a fresh credential on this device. The account's signer stays the same, and old recovery kits still unlock it. The toast reads "Credential reissued · Signer unchanged · new recovery kit saved".
10. **Agent guardrails.** An AI agent spends on its own, within its budget and allowlist. Anything outside them comes to you, and only your mind can approve it.
11. **Transparency.** Month-apart results from 16 people, the cost of ML-DSA against Ed25519, and a plain list of what's real, replayed or simulated.

### 7.5 Marketing

The PNGs show every page in full, and the two specs give the structure. This is the text in reading order.

- **Nav:** noha · نُهى · mind · How it works · Security · Research · Developers · About · Testnet · Get started
- **Footer:**
  - noha · نُهى · mind · A quantum-safe Stellar account you unlock with your brain signal. · Testnet
  - Product: How it works · Security · Attack Lab · Agent guardrails
  - Research: Evidence · Threat model · Limitations
  - Developers: Run it locally · Protocol · Contracts
  - Noha: About · FAQ · Contact
  - © 2026 Noha · Research prototype on Stellar testnet. Not a production wallet. · noha.network
- **CTA band footnote (every page):** Research prototype · Stellar testnet · no real funds

**Home**
- **Hero:**
  - Quantum-safe · ML-DSA · Smart account on Stellar · Your mind / is the key.
  - Noha is a Stellar account you unlock with your brain signal. It checks that it’s you, and that you’re here, then signs with a post-quantum key. Take the headset off and it locks.
  - Get started · Play video · 2 min
  - ML-DSA-44 signatures · 90 s presence window · Stellar testnet
  - Move your pointer to tilt it. It pulses when you blink. · Scroll
- **01 Problem:**
  - The problem · Faces can be faked. Keys can be broken. · Deepfakes already pass the face and voice checks many apps rely on. And a large enough quantum computer will break the signatures that guard most wallets today.
  - Faces and voices can be cloned · A convincing deepfake can pass a selfie check. Anything you can photograph or record can be copied. · → Noha reads a live brain signal
  - Keys get phished · Seed phrases and private keys are copied, phished and leaked. Whoever holds the key holds the money. · → The key only opens while you’re present
  - Quantum breaks today’s signatures · Shor’s algorithm on a large quantum computer breaks Ed25519 and ECDSA, the schemes most wallets sign with. · → Noha signs with ML-DSA-44 (FIPS 204)
- **02 Signal:** The signal · One signal, read four ways. · A soft headband reads four channels of your brain signal: two over your forehead, two behind your ears. Noha learns how yours looks in about two minutes. · The raw signal never leaves your device. · Works with a Muse S headband, or a replayed recording. · Four channels · 256 Hz · Band power · How strongly each rhythm shows up. The shape is yours; Noha checks it, not your thoughts.
- **03 You and live:**
  - You, and live · It checks it’s you. And that you’re here. · Your signal is matched against what Noha learned, on this device. Then a random blink pattern proves a live person is wearing the headset, not a recording.
  - Step 1 · Is it you? · Compared with your enrollment, on this device. Nothing is uploaded.
  - Step 2 · Are you here? · One of eight random blink patterns, answered within 6 seconds. A recording can’t know which one is coming.
- **04 Quantum-safe:** Same scale · one dot per byte · ML-DSA-44 next to Ed25519 · ML-DSA-44 signature · 2,420 bytes · Ed25519 signature · 64 bytes · Illustrative bytes. Real signatures are random-looking too. · Signed with / ML-DSA-44. · NIST standardised ML-DSA in 2024 as FIPS 204. Its signatures are bigger, and built to hold up against quantum computers. Your account only accepts them. · Per signature. Ed25519 uses 64. · Verify cost on Soroban, against Ed25519. · 1,574,740 vs 752,576 CPU instr.
- **05 Present to pay:** Present to pay · Take the headset off. / It locks. · While you wear it, Noha sends a heartbeat to the chain every 30 seconds. Payments only go through within 90 seconds of the last one. · Wearing headset · Last heartbeat 12 s ago. Payments are open for another 78 s, and the next heartbeat extends it. · Refused · no heartbeat · No heartbeat for 90 s. The account contract refuses to spend until you put the headset back on.
- **06 Limits:** Limits · Your rules, / enforced on chain. · A daily cap lives in the account contract itself, not in the app. Even if someone got past every check, they could only spend what the cap allows. · Today · 46 of 200 XLM spent · planned · The cap is checked by the account contract on every payment. · Spending also needs a fresh presence heartbeat. · A passkey for large payments is planned for the next account version.
- **07 Agents:** Travel agent · Budget 50 XLM a day · 1 waiting for you · Paid Seatmap API · Blocked unknown merchant · Today the budget is enforced by the Noha app. On-chain agent rules are planned. · Agents · Let an agent spend. Within reason. · Give an AI agent a small budget. Anything above it waits for you, and you approve it with your mind.
- **08 Attack Lab:**
  - Attack Lab · Try to break it. · Ten attacks run against the real checks, live. Each run shows where it stopped, and links the testnet receipt when the chain was involved. · Pick one and run it · Open the lab
  - Last run · Forged signature · Stopped by the account contract · Signed with a key that isn’t the account’s. The contract rejected it.
  - A payment 90 s after the last heartbeat. Refused on chain.
  - Four sensors: 0 of 675 tries by other people got in, a month apart. With a 61-channel cap, 1 did, and the daily cap limits that loss. · OpenNeuro ds004148 · 16 people
- **09 Honest:** Honest by default · What’s real, what’s replayed. · Every screen says what it shows: a live headset, a replayed recording or a simulation. Here is the whole list. · See the evidence
- **CTA band:** Noha · Arabic for mind, intellect · Your mind is the key. · Try Noha on Stellar testnet with a replayed recording, or bring a Muse headset and use your own signal.
- **Video player:**
  - The story · 2 min · captions on · Two minutes · Why your mind is the key
  - Chapter 3 of 5 · Four sensors read your brain signal. No one else has quite the same rhythm.
  - Chapters: Faces can be faked · Keys can be broken · Your mind is the key · Present to pay · Try to break it
  - Watch again · Stellar testnet · research prototype

**How it works**
- **Hero:** How it works · From a brain signal to a signed payment. · Six steps, most of them on your device. Here is what happens at each one, and what it proves.
- **On this page:** Learn your signal · Unlock the key · Prove you’re here · Sign the payment · Stay present · Recover
- **01:** Noha learns how your signal looks. · Four short tasks, about two minutes: eyes open, eyes closed, counting backwards, and blinking on cue. Noha builds a model of your signal on this device. · Learned so far · From 100, in threes ([9.5](#9-open-questions-and-known-gaps)) · Proves: Only you produce this pattern. The model never leaves the device.
- **02:** Your signal unlocks the key. · When you put the headset on, Noha checks your signal against the model. A match lets it rebuild your ML-DSA-44 key using error correction (BCH). The key is never stored. · The key exists only while it’s really you.
- **03:** A blink proves you’re here. · Noha asks for one of eight blink patterns, chosen at random, with six seconds to answer. A recording can’t know which one is coming. · A live person is wearing the headset right now.
- **04:** The key signs the payment. · You see exactly what you’re approving: amount, recipient and your limit. The ML-DSA-44 key signs it, and the account contract on Stellar checks the signature. · The contract only accepts signatures from your key.
- **05:** Heartbeats keep the account open. · While you wear the headset, Noha sends a presence heartbeat every 30 seconds. Spending works only within 90 seconds of the last one. · No heartbeat for 90 s, no spending. Even with the key.
- **06:** Recover on a new device. · At enrollment you save a recovery kit, encrypted with ML-KEM-768. To restore, you need the kit, its passphrase, and your mind. · Restoring needs all three · The kit file, encrypted with ML-KEM-768. · The kit passphrase you chose. · Your mind: the same signal check as unlocking. · A stolen kit alone can’t unlock anything.
- **CTA:** See it for yourself.

**Security**
- **Hero:** Security · Built to fail safe. · What Noha defends against, how it does it, and where it falls short. Nothing here has been audited yet.
- **01 Four checks:**
  - Four checks, / every payment. · Each one can stop a payment on its own. Two run on your device. Two are enforced on chain by the account contract.
  - It’s you · Your signal is matched against your enrolled model, on this device. · On device · stops impostors
  - You’re live · A random blink challenge with a 6 s deadline. A recording can’t answer it. · On device · stops replays
  - A quantum-safe signature · Payments are signed with ML-DSA-44. The contract rejects anything else. · On chain · stops forged signatures
  - Present, and within limits · A heartbeat in the last 90 s and room under the daily cap, or the contract refuses. · On chain · stops stale and runaway spending
- **02 Threats:**
  - What we defend against. · Each of these is a scenario in the Attack Lab, so you can run it and watch where it stops.
  - Someone else wears the headset · Signal match · 0 of 675 tries got in with four sensors
  - A recording of your signal · Blink challenge · one of 8 patterns, 6 s to answer
  - A forged signature
  - Spending after you leave
  - The fee payer’s key is broken · It can pay fees, never spend · simulated quantum break
  - Your recovery kit is stolen · Useless without its passphrase and your mind
  - Open the Attack Lab
- **03 Limitations:**
  - Where it falls short. · We would rather you hear it from us.
  - Some owners fail to verify a month later: 31 of 45 tries passed with four sensors. They try again.
  - With a 61-channel lab cap, 1 of 675 impostor tries got through. The daily cap limits that loss.
  - The headset itself isn’t authenticated.
  - Outside live mode, the match and blink are illustrative.
  - Not audited. Stellar testnet only. No real funds.
- **CTA:** Try to break it. · Run the Attack Lab yourself. Every attack shows where it stopped, with a testnet receipt when the chain was involved.

**Research**
- **Hero:** Research · Measured, / not promised. · How often Noha lets the right person in and keeps everyone else out, measured on public recordings from 16 people.
- **01 Results:**
  - Impostor tries accepted. Four sensors, a month apart.
  - Owner tries accepted a month later. The rest retry.
  - Impostor tries accepted with a 61-channel lab cap.
  - Verify cost of ML-DSA-44 against Ed25519 on Soroban.
- **02 Evidence:** Every configuration / we tested. · Owner: the right person, a month later. Others: everyone else trying to get in. Every time: owners who passed on every try.
- **03 Method:**
  - How we measured it. · Simple on purpose, so anyone can rerun it.
  - Dataset · Public EEG recordings of 16 people from OpenNeuro, with sessions about a month apart.
  - Protocol · Enroll on the first session, test on the later one. Everyone else’s recordings play the impostors. · Held out, a month apart
  - What we don’t know yet · 16 people is a small sample, and a lab cap is not the Muse headband. Live numbers will differ. · Open question
- **CTA:** Check our numbers. · The Transparency screen in the app shows the same evidence, next to what is replayed and what is simulated.

**Developers**
- **Hero:** Developers · Run it on / your machine. · The engine, the mock server and the web app all run locally. Start with mock data, then try a replayed recording or your own Muse S headband.
- **01 Quick start:**
  - Two commands. · From the repository root. The web app talks to the engine on port 8787.
  - Three modes, always labelled:
    - Mock: Generated by the mock server. Good for building screens.
    - Replay: Public lab recordings, played back through the engine.
    - Live: Your own Muse S headband.
- **02 Event stream:** One stream of events. · The web app listens to a single stream. Every event carries its mode, so the interface can always say what it shows. · Types live in @noha/protocol. States: LOCKED, ACQUIRING, CHALLENGE, PRESENT and DEGRADED.
- **03 Where it runs:**
  - Device and chain. · Your signal stays on your device. The chain only sees signatures, heartbeats and payments.
  - On your device:
    - Signal match and blink challenge
    - Key recovery with BCH error correction
    - ML-DSA-44 signing
    - The raw signal never leaves the device
  - On Stellar testnet:
    - The account contract verifies ML-DSA-44 signatures
    - Spending needs a heartbeat from the last 90 s
    - A daily cap on every payment
    - Network fees come from a separate Ed25519 fee payer
- **CTA:** Start with mock data. · Everything on this site runs on your machine and on Stellar testnet. No real funds.

**About**
- **Hero:** About · Noha means mind. · Noha (نُهى) is Arabic for mind, or intellect. It is a research prototype built around one question: what if paying needed you, present, right now?
- **01 Principles:**
  - What we hold to. · Four rules every screen and every contract call follows.
  - Honest by default · Every screen says whether it shows a live headset, a replayed recording or a simulation. · A mode chip on every screen
  - Your signal stays with you · The raw signal never leaves your device. Only signatures and heartbeats reach the chain. · On device
  - Fail safe · Take the headset off and the app locks. Spending stops within 90 seconds. · Enforced by the account contract
  - Quantum-safe from the start · Payments are signed with ML-DSA-44, a post-quantum signature standard. · NIST FIPS 204
- **02 Status:**
  - Where it stands. · A research prototype. Here is what that means today.
  - Runs on Stellar testnet. No real funds.
  - Not audited.
  - Evidence so far comes from public recordings of 16 people.
  - Passkey and guardian signers are planned for the next account version.

**FAQ**
- **Hero:** FAQ · Questions, answered. · Short answers, with the evidence one click away.
- **Aside:** Still unsure? · Every number on this site comes from the same evidence the app shows. · Read the research
- **The basics:**
  - Can Noha read my thoughts? No. It looks at the shape of your signal, how strongly each rhythm shows up, not at what you are thinking. The raw signal never leaves your device.
  - Do I need a headset to try it?
  - Why the name?
- **Security:** What happens if I take the headset off? · What if someone steals my recovery kit? · Is it safe against quantum computers? · How accurate is it?
- **Using it:** Can I use real money? · Can an AI agent spend for me? · Do I need a passkey?
- Only the first answer is written in Figma. Write the other answers from this guide and the pages above, without new claims.

**404:** Nothing here. · This page doesn’t exist, or it has moved. · Back to home · Get started

## 8. Example data

All screens use the same example data, so the flows read as one story. These are design examples; bind the real values.

| Item | Example | Source |
|---|---|---|
| Account | `CBQ7…M2XA` | — |
| Balance | 1,240.00 XLM (≈ $148.80) and 320.00 USDC | — |
| Daily limit | 200 XLM, with 46 XLM spent today | — |
| Example payment | 25 XLM to Ada (`GBX4…K4Q`) | — |
| New-address example | `GDDGWOELEPMVX6GVEPSIDBR4LFDZNDL6GUHEU3KXZUNFQCWIWCZAWIKK`, a checksum-valid random key that belongs to no one | — |
| Passkey | Above 100 XLM (planned) | `docs/SECURITY.md` |
| Agent | Budget 50 XLM a payment with an allowlist. Northwind Air asks for 86 XLM (flight change fee), which makes 132 of 200 XLM. | — |
| Presence window | 90 s; heartbeats 30 s apart; healthy shows "Expires in 72 s · Last beat 18 s ago" | `docs/onchain.md`, `docs/PRESENCE.md` |
| Signature | ML-DSA-44 (FIPS 204): 1,312-byte public key, 2,420-byte signature; tx `7c1e…a94f`, ledger #5,129,334 | `docs/onchain.md` |
| Credential | `cred_7f3a…d21c`, issued 16 Dec 2026; ML-KEM recovery kit saved 16 Dec | — |
| Evidence | The cross-month counts, as published | `docs/CROSSDAY_METRICS.md` |
| Verify cost | ML-DSA-44 against Ed25519: 1,574,740 against 752,576 CPU instructions (2.1×) | `docs/research/R1-stellar.md` |

Today the deployed account enforces the heartbeat and bounded transfers. The passkey, guardian, agent limits and approval escalation run only on private local ledgers, in the guarded V2 contract (`docs/DECISIONS.md`), so the app shows them as Planned.

## 9. Open questions and known gaps

1. **Honesty labels need the owner's call.**
   - The design consolidates labels into one ModeChip per screen, because the owner asked for fewer disclaimers.
   - Request 001 asks to keep mode, simulation and contact-proxy labels visible, and `system.mode` sends those labels in `labels`.
   - Until the owner decides, follow request 001. Show each of the `labels` as a Neutral Chip after the ModeChip. Put a "Simulated" Chip (Neutral, test-tube icon) next to any simulated value, and write "proxy" next to the TP9 and TP10 contact in replay.
   - A proposed alternative is a ModeChip that expands on hover or focus to list the labels.
2. **Testnet badges.** The brief asks for a testnet badge on every chain action. The design carries "Testnet" in the ModeChip on every screen and names the network in chain-action copy. Add `TestnetBadge` next to submit buttons and receipts if the owner wants both.
3. **Planned passkey.** These parts design a passkey that the account doesn't enforce yet; Security shows it as Planned:
   - Onboarding 6 Passkey.
   - Send 4 Passkey needed.
   - "passkey over 100" in onboarding 7.
   - "Passkey required above 100 XLM" in the Wallet.
   - The Passkey FactorTile.

   Until the account reports a passkey signer, skip onboarding step 6 and hide the passkey rows. Keep the Planned row in Security.
4. **Revoke against reissue.**
   - The brief's tour step was "Revoke and reissue", and the protocol has a `revoke` intent kind. The Security flow (`docs/SECURITY.md`) says reissue keeps the signer and old kits still unlock it, so the tour follows the Security flow.
   - If credential revocation ships, update tour step 9 and Security 5 together.
5. **Enrollment task copy.** Onboarding 4 says "From 100, in sevens", while How it works says "From 100, in threes". Use whatever the enrollment protocol uses, in both places.
6. **Attack Lab 5 source.**
   - The "1 in 675" result comes from the 61-channel lab cap (`memory_cap61_paired`), not the four-sensor setup, which let in 0 of 675.
   - Label the source as the lab cap (request 004) and keep the four-sensor result next to it.
7. **The Console Locked frame shows two moments.** It reads "Spending stops in 72 s" next to "Expired · Last beat 104 s ago". Derive both from `chain.heartbeat`: before expiry show "Spending stops in N s", and after it "Expired · Spending paused".
8. **Only MOCK has a raw signal.** Figma draws live traces on REPLAYED screens. In code, REPLAYED and LIVE get no `eeg.frame` ([6.3](#63-live-replayed-and-mock)).
9. **Phone coverage.** The phone pass has only the Console, the Wallet, three Approve steps, and Home with its menu. Lay out other phone screens with the rules in [5.5](#55-phone-390): single column, compact variants, no scaling.
10. **Widths between phone and desktop** are not drawn. Use the defaults in [5.4](#54-widths-and-heights-not-drawn).
11. **Liquid glass.**
    - The planned dependency for glass controls is `npx shadcn@4.24.1 add https://liquidglass.onemorethink.dev/r/liquid-glass.json` (MIT). It needs React 19, Tailwind v4 and WebGL2.
    - Use it on controls only, with the `--backdrop-glass-liquid` fallback. Log it in `docs/DECISIONS.md` when you add it.
12. **IntervalChart** (error rate by window length) stays off until it is bound to the real `metric_*` and `reference_*` fractions from `GET /metrics`. Its Figma values are placeholders.
13. **Small gaps.**
    - Button Primary Hover is drawn the same as Default; a hover change would need a new token.
    - The dialog scrim blur (Figma 16) has no exact token, so use `calc(var(--blur-sm) / 2)`.
    - The Hero3D poster for the marketing fallback has not been exported yet.

14. **Data the designs show that the protocol doesn't carry yet.** Hide these elements, or show "Unavailable", until `@noha/protocol` has them:
    - Past transactions, for Wallet / History and Recent activity. Only live `chain.tx` events exist.
    - Today's spend and the daily cap as numbers, for IntentSummary, AmountGauge and the Wallet limits. `Account.rules` is a list of strings.
    - Contacts and their names, for Send.
    - Fiat values such as "≈ $148.80". There is no price source.
    - The match threshold (0.80), and per-blink detection ("Blink 1 of 2 · Detected").
    - The agent's budget, spend and allowlist. Only `Requests` and `Resolution` exist.
    - The credential's issue date and the recovery kit's status. `Reissued` has only `credentialId`.
    - The end of an attack run, and the checkpoint each `attack.step` belongs to, which DefensePath needs.

## 10. Attribution

- **Icons:** [Solar](https://www.figma.com/community/file/1166831539721848736) by 480 Design, CC BY 4.0. The app must credit it, for example on the About page or in Transparency.
- **Token glyphs:** cryptocurrency-icons (atomiclabs), CC0.
- **Fonts:** Geist and Geist Mono (Vercel) and Readex Pro, all under the SIL Open Font License 1.1.
