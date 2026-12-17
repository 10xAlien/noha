# Integration requests

| ID | From | To | Need | Status |
| --- | --- | --- | --- | --- |
| 001 | Platform | UI | Replace the Phase 0 event viewer when ready. Consume `useEngine()` from `apps/web/src/lib/engine.ts`. Keep mode, simulation and contact proxy labels visible. | Open |
| 002 | Platform | UI | Only synthetic mock traffic includes `eeg.frame`. In replay, use band power and heuristic quality. Show unavailable for missing match, authentication, chain or heartbeat data. | Open |
| 003 | Platform | UI | In replay, show the optional [`auth.trial`](../../packages/protocol/CHANGELOG.md) status as a separate local experiment with a simulated blink response. Treat repeated events with the same `finishedAt` as one result. Keep live presence and payment controls disabled. Label `/metrics` held-out aggregate rates separately from this trial. | Open |
| 004 | Platform | UI | Show [historical cross-day counts](../CROSSDAY_METRICS.md) separately from the current replay. Include enrollment failures, verified other-person attempts, the lab-cap source and the number of people verified every time. | Open |
| 005 | Platform | UI | Use [the replay evidence reader](../../apps/web/src/lib/evidence.ts) for archived controls and metrics. Label positive steps and historical receipts. Keep the initial and site-adjusted studies distinct. A missing or invalid archive has no outcome. | Open |

Coordinate branch changes here. The platform agent will leave design files and visual implementation work untouched.

For this desktop checkout the UI worktree is under the managed Codex worktrees directory at `ui/noha`. Keep the existing local design work separate from the platform commits. The owner requested commit author 10xAlien. Use per-command identity overrides and the account's scoped GitHub token without switching the default login.
