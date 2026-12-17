# Marketing pages

Spec for the marketing pages other than Home, which has its own spec in [`landing.md`](landing.md). The PNGs in this folder are `site-how-it-works-1440.png`, `site-security-1440.png`, `site-research-1440.png`, `site-developers-1440.png`, `site-about-1440.png`, `site-faq-1440.png` and `site-404-1440.png`. The handoff guide is [`../HANDOFF.md`](../HANDOFF.md).

Every page in this spec:
- Is 1440 wide, sits on page 04 Marketing → section [Pages](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=135-2943), and is built only from the [Marketing kit](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=119-1640) and the app kits.
- Has the same frame: `MarketingNav`, then a `SectionHeader` (Size Page) hero, the sections, a `CTABand` and the `Footer`.
- Is static. The numbers come from the same sources the app's Transparency screen uses.

## Shared rules

- Section rhythm:
  - Page hero: 120 px top and 96 px bottom.
  - Sections: 96 px top and bottom, with 48 px between the header and the content.
  - Content width is 1200 px at 1440.
- Titles break by meaning, never with one word left on the second line. The Figma titles carry explicit line breaks.
- Motion: sections reveal with opacity and a 12 px rise, using the `gentle` spring. With reduced motion, everything is visible.
- The call to action is always **"Get started"**.

## How it works · [`135:2944`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=135-2944)

- Hero: "From a brain signal to a signed payment."
- Layout: on the left, a sticky 240 px "On this page" index of `StoryRailItem`s (Active, Upcoming, Done). On the right, six steps. Each step has an eyebrow, a title, a paragraph, an app component in a panel, and a "Proves" line.

  | Step | Component |
  |---|---|
  | 1 Learn your signal | Mindprint Learning + ProgressRow × 4 |
  | 2 Unlock the key | Mindprint Matched + UnlockPath |
  | 3 Prove you're here | BlinkWindow |
  | 4 Sign the payment | IntentSummary |
  | 5 Stay present | HeartbeatPulse Healthy + LedgerStrip |
  | 6 Recover | RecoveryKit + LimitItem × 3 |

- Behaviour:
  - The index sticks at 120 px from the top.
  - The active item follows the step in view (IntersectionObserver, 40% threshold).
  - The items are links to `#step-1` … `#step-6`.
- CTA: "See it for yourself.", with no wordmark.

## Security · [`138:3318`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=138-3318)

- Hero: "Built to fail safe." The lede says plainly that nothing has been audited yet.
- 01 Four checks: four FeatureCards in two columns.

  | Card | Where it runs |
  |---|---|
  | It's you | On device |
  | You're live | On device |
  | A quantum-safe signature | On chain |
  | Present, and within limits | On chain |

- 02 Threats: a panel of six `DetailRow` (Text) items, threat → defence. Two rows cite the testnet receipts `fc96…acb8` and `15b9…7910`. A Secondary button opens the Attack Lab.
- 03 Limitations: five `LimitItem`s. They cover the owner retry rate, the 61-channel 1 of 675 result, the unauthenticated headset, the illustrative match outside live mode, and "Not audited · testnet".
- CTA: "Try to break it."

## Research · [`138:3571`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=138-3571)

- Hero: "Measured, not promised."
- 01 Results: four `StatBlock`s: 0/675, 31/45, 1/675 and 2.1×. Each has its source line.
- 02 Evidence:
  - The `Columns` header (Model, Owner passed, Others let in, Passed every time) and four `EvidenceRow`s, the same four as Transparency / 1 Overview.
  - Below it, the signature-size panel (`SignatureMatrix` × 2) and `CostBars`.
- 03 Method: three FeatureCards (dataset, protocol, what we don't know yet).
- `IntervalChart` is deliberately **not** on this page. Its Figma values are placeholders until it is bound to the `metric_*` and `reference_*` fractions from `GET /metrics`.
- CTA: "Check our numbers."

## Developers · [`139:5411`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=139-5411)

- Hero: "Run it on your machine."
- 01 Quick start:
  - A `CodeBlock` (Shell) with `make mock`, `pnpm --filter web dev` and `make replay`. These are the real Makefile targets. The block has a copy button.
  - Beside it, a "Three modes" panel with a `ModeChip` (MOCK, REPLAYED, LIVE) for each mode.
- 02 Event stream:
  - Thirteen `DetailRow` (Mono) items: plain description → event type, from `packages/protocol/index.d.ts`.

    | Group | Event types |
    |---|---|
    | Mode | `system.mode` |
    | Signal | `eeg.frame`, `eeg.quality`, `eeg.bands` |
    | Auth | `auth.score`, `auth.trial` |
    | Liveness | `liveness.challenge`, `liveness.result` |
    | Presence | `presence.state` |
    | Chain | `chain.heartbeat`, `chain.tx` |
    | Agent | `agent.request` |
    | Attack Lab | `attack.step` |

  - A JSON example of `presence.state`.
  - If the protocol changes, update this table from the CHANGELOG.
- 03 Where it runs: two panels.

  | On device | On Stellar testnet |
  |---|---|
  | Signal match and blink | Signature verification |
  | BCH key recovery | 90 s heartbeat window |
  | ML-DSA-44 signing | Daily cap |
  | The raw signal stays on the device | Separate Ed25519 fee payer |

- CTA: "Start with mock data."

## About · [`139:5723`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=139-5723)

- Hero: "Noha means mind." In the lede, the Arabic name نُهى is set in Readex Pro, using `--font-brand`.
- 01 Principles: four FeatureCards: Honest by default, Your signal stays with you, Fail safe, Quantum-safe from the start.
- 02 Status: four `LimitItem`s (testnet, not audited, evidence from 16 people, passkey and guardian planned).
- CTA with the Wordmark: "Your mind is the key."

## FAQ · [`140:4225`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=140-4225)

- Hero: "Questions, answered."
- Layout:
  - On the left, a sticky 280 px aside: "Still unsure?" with a Secondary "Read the research" button.
  - On the right, three groups (The basics, Security, Using it) of `FAQItem`s, ten questions in all.
- Accordion: each item is a `button` with `aria-expanded` and `aria-controls`.
  - Several items can be open at once. The first is open on load.
  - The chevron rotates 180° in 140 ms.
- CTA: "Try it yourself."

## 404 · [`140:4424`](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=140-4424)

- A fixed 1440 × 900 frame. It is the nav plus a centred Mindprint (Flatline), "Nothing here." and "This page doesn't exist, or it has moved."
- Actions: Primary "Back to home" and Secondary "Get started".
- Respond with an HTTP 404 status. Don't redirect.
