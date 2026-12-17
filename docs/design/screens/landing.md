# Landing (Home)

Spec for the marketing Home page. The PNGs in this folder are `site-home-1440.png`, the four `site-home-video-*-1440.png` states, `site-home-scrolled-sticky-nav-1440.png`, `site-home-390.png` and `site-home-menu-390.png`. The handoff guide is [`../HANDOFF.md`](../HANDOFF.md).

- **Figma:** page 04 Marketing → section Home → frame [Home](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=130-37) (1440 wide, about 10,800 tall).
- **States:**
  - [Video opens](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1060)
  - [Playing](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1403)
  - [Paused with chapters](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1574)
  - [Ended](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-1772)
  - [Scrolled, sticky nav](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=133-2189)
- **Components:** the [Marketing kit](https://www.figma.com/design/daEQzUU9TlUSRdg66VFiGI?node-id=119-1640) plus the app kits listed per section below.

The page is static. The only live element is the optional 3D hero. Every number on it comes from the documents cited in [Example data](../HANDOFF.md#8-example-data).

## Sections

| # | Section | Figma | Built from | Scroll motion | Reduced motion |
|---|---|---|---|---|---|
| — | Hero | `130:38` | MarketingNav (Top), QuantumBadge, VideoButton, Button Primary "Get started", Hero3D | Rings breathe; pointer tilts; blink every 8 s | Static Hero3D Idle poster (SVG) |
| 01 | Problem | `130:289` | SectionHeader, 3 × FeatureCard | Cards rise in, 60 ms stagger | Visible, no motion |
| 02 | Signal | `131:292` | SectionHeader, LimitItem, EEGTrace × 4, ModeChip REPLAYED, BandBars | Traces draw left to right once in view, then scroll at the replay rate | First frame of the replay, frozen |
| 03 | You and live | `131:398` | ConfidenceRing (Accept), BlinkWindow | The ring fills to 94; the blink pattern plays once | Settled ring, pattern visible |
| 04 | Quantum-safe | `131:463` | SignatureMatrix (ML-DSA-44, Ed25519), StatBlock × 2 | Dots fill in row order, so the size difference reads as time | Both matrices full |
| 05 | Present to pay | `132:456` | Toggle, PresencePill, HeartbeatPulse, LedgerStrip, TxRow (Failed) | The visitor flips "Wearing headset"; the right panel plays lock → expired → refused | Both panels shown side by side, static |
| 06 | Limits | `132:593` | AmountGauge (FIXED 704), LimitItem × 3, TestnetBadge | The gauge fills to 46 of 200 | Settled gauge |
| 07 | Agents | `132:643` | Chip, EscalationCard, AgentEvent × 3 | Events arrive top to bottom, 120 ms apart | All events shown |
| 08 | Attack Lab | `133:666` | AttackRow × 10, DefensePath, FeatureCard × 3 (receipts) | Rows tick Not run → result like a test run, 120 ms each; then the receipts rise | Final results only |
| 09 | Honest | `133:814` | TruthRow × 7, Button Ghost | Rows reveal top to bottom, 40 ms stagger. Kind chips never animate colour. | Visible |
| — | Call to action | `133:895` | CTABand (with Wordmark) | The wordmark draws in once | Static |
| — | Footer | `133:927` | Footer | — | — |

Text reveals use `transform` and `opacity` only. Reveals must already be visible when JavaScript or motion is off.

## Hero 3D

- **Object:** the Mindprint in 3D, with no lens.
  - Four channel rings, front to back: AF7 (radius 206, z 118), AF8 (182, 44), TP9 (158, −30), TP10 (134, −104).
  - Each ring has a harmonic wobble driven by the replayed signal, plus two echo trails at opacity 0.34 and 0.14.
  - A dotted lattice floor sits at z −178, with a 30 px pitch and a 280 radius.
  - White line work only: `--color-text-primary` at four strengths. No glow, no colour.
- **Figma variants:** `Hero3D` (`119:2237`) has four poses: Idle, Left (yaw −15°), Right (yaw +15°) and Blink. Idle is the poster.
- **Idle:** the rings breathe at about 0.2 Hz on top of a small high-frequency wobble.
- **Pointer:** yaw up to ±15° and pitch up to ±8°, using a spring with stiffness 120 and damping 20. The rings parallax by depth.
- **Blink:** every 8 s the two front rings (AF7, AF8) bulge forward and the object scales to 0.97 for 240 ms. This is the blink check, shown as a gesture.
- **Build:** a React Three Fiber canvas, lazy-loaded after the hero text paints.
  - Rings use `TubeGeometry` with a vertex wobble; the floor uses `Points`.
  - DPR is clamped to 1.5. PerformanceMonitor steps down to 2D.
  - The 2D fallback is a canvas with the same perspective projection as the Figma poses. The last fallback is the SVG poster.
- **Pausing:** rendering pauses when the hero is off screen or the tab is hidden.
- **Hint:** the line "Move your pointer to tilt it. It pulses when you blink." is hidden on touch devices.

## Nav

`MarketingNav`:
- **Top:** transparent over the hero.
- **Scrolled:** after 24 px of scroll it becomes a glass capsule bar (`Glass/Liquid` on the bar only), 160 ms.
- **Links:** How it works, Security, Research, Developers, About. The current page uses NavLink `Current` with `aria-current="page"`.
- **Right side:** TestnetBadge and Primary "Get started", which goes to onboarding 1 Welcome.

## Video player

`VideoPlayer` (`127:2312`) opens from `VideoButton` ("Play video · 2 min").

- **Dialog:** a modal dialog with `role="dialog"` and `aria-modal="true"`, labelled "The story".
  - Focus is trapped while it is open. On close, focus returns to the VideoButton.
  - The scrim is `bg/scrim` plus `blur/md`. The page behind is inert.
- **States:** Poster → Playing → Paused (shows the chapter list) → Ended (Watch again + Get started). Controls hide after 2.5 s without pointer movement while playing, and show again on any key or pointer move.
- **Chapters**, from a WebVTT chapters track:

  | Start | Chapter |
  |---|---|
  | 0:00 | Faces can be faked |
  | 0:18 | Keys can be broken |
  | 0:36 | Your mind is the key |
  | 1:02 | Present to pay |
  | 1:28 | Try to break it |

  The video runs 2:00. The scrubber is segmented by chapter. Hovering shows a tooltip with the chapter and the time.
- **Keys:**

  | Key | Action |
  |---|---|
  | Space or K | Play or pause |
  | ← or → | Seek 5 s |
  | J or L | Seek 10 s |
  | Home or End | Jump to the start or end |
  | M | Mute |
  | C | Captions |
  | F | Full screen |
  | Esc | Close |

  The scrubber is a `role="slider"` with `aria-valuetext` such as "0:47 of 2:00, Your mind is the key".
- **Captions:** a WebVTT file. They are off by default, and the choice is remembered. Captions sit above the control bar and never under it.
- **Errors:** if the video fails, the screen shows "The video didn't load" with a Retry button, and the chapter list stays usable.
- **Reduced motion:** there is no autoplay animation of controls. The player still plays only when the visitor presses play.
- **Prototype:** flow "Home and video" on page 04 goes Play video → Poster → Playing ⇄ Paused (the controls, a chapter or Space) → Ended, which comes after 10 s or on End. Close and Esc return to Home. Get started in Ended is not wired, because onboarding is on page 03.

## Phone (390)

Figma: `147:669` (Home) and `156:1396` (open menu) on page 06. The order stays the same as desktop; rows stack into one column.

- **Nav:** the logo, a small Get started, and a menu button. The menu is a full-height sheet with five MenuLink rows, the testnet note and a full-width Get started. Focus moves to the first link; Esc or Close returns focus to the menu button, and the page behind does not scroll.
- **Hero:** eyebrow, headline, lede, actions, then the 3D object at 350 px. The object has no ring labels on phones. It tilts with device orientation only when the visitor allows it; otherwise it only breathes and blinks.
- **Sections:** 20 px side padding, 64 px top and bottom. Headers use `SectionHeader` Size=Compact (Display/L).
- **Component swaps:**
  - In 03, the blink step shows `Mindprint` (State Blink, value "1.4 s", caption "Blink twice") instead of the 520 px `BlinkWindow`.
  - In 04, the Ed25519 grid uses `SignatureMatrix` Fit=Hug, so no empty square sits under 64 bytes.
  - In 06, a one-line meter replaces the 704 px `AmountGauge`.
  - In 07, `EscalationCard` is Size=Compact: Approve on top, Deny below, both full width.
  - In 08, the defence path is hidden and the attack list stays.
  - In 09, `TruthRow` is Size=Compact: the note sits under the part and status.
- **Text size:** no text under 11 px. Components are never scaled down; a phone variant is used instead.

## States

| State | What shows |
|---|---|
| Loading | Hero text and the SVG poster paint first. The 3D canvas fades in over 320 ms once ready. |
| No WebGL or a weak GPU | The 2D canvas, then the SVG poster |
| Reduced motion | No pinning, no scrubbed timelines. Each section shows its settled frame. |
| Video error | As described under Video player |

## Copy rules

- The call to action is always **"Get started"**.
- Claims cover only what the platform does today. Planned features say "planned".
- Honesty labels are kept to one ModeChip (section 02), one TruthRow table (09) and the footer line. There are no per-card disclaimers.
