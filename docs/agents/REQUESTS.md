# Integration requests

| ID | From | To | Need | Status |
| --- | --- | --- | --- | --- |
| 001 | Platform | UI | Replace the Phase 0 event viewer when ready. Consume `useEngine()` from `apps/web/src/lib/engine.ts`. Keep mode, simulation and contact proxy labels visible. | Open |
| 002 | Platform | UI | Only synthetic mock traffic includes `eeg.frame`. In replay, use band power and heuristic quality. Show unavailable for missing match, authentication, chain or heartbeat data. | Open |

Coordinate branch changes here. The platform agent will leave design files and visual implementation work untouched.

For this desktop checkout the UI worktree is under the managed Codex worktrees directory at `ui/noha`. Keep the existing local design work separate from the platform commits. The owner requested commit author 10xAlien. Use per-command identity overrides and the account's scoped GitHub token without switching the default login.
