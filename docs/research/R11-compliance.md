# R11 · Full Orbit submission readiness

## Findings

The [event listing](https://lumenloop.com/events/stellar-hacks-full-orbit) reports an open theme, a public source repository, reproducible run steps and verifiable Stellar deployment. It lists December 14 at 16:00 UTC through December 29 at 20:00 UTC, 2026 as the submission window. Treat these dates as provisional until confirmed with the organizer.

The organizer's tabs were unavailable via both the research browser and direct retrieval. The following checklist applies the owner's supplied brief. It does not represent an independent reading of the latest official rules.

## Sources

- [Organizer overview](https://dorahacks.io/hackathon/stellar-hacks-full-orbit/detail), [rules](https://dorahacks.io/hackathon/stellar-hacks-full-orbit/rules), [resources](https://dorahacks.io/hackathon/stellar-hacks-full-orbit/resources), [ideas](https://dorahacks.io/hackathon/stellar-hacks-full-orbit/ideas)
- [Platform brief](../agents/BRIEF.md) sections 0, 11 and 15. [R1](R1-stellar.md) and [R2](R2-accounts.md) track upstream version evidence independently of the event page.

## Decision

Keep development private per the owner's instruction. Reconfirm publication and submission with the owner. Keep dated, original changes, the license and clear local commands. Use testnet only. Record the actual compiled hashes, contract IDs, network, success and failure receipts and how to verify them. Simulation errors alone are insufficient. Keep keys, private data, datasets, unlicensed assets and evaluator-directed instructions out of Git.

Check a fresh clone, local replay labels, usability, accessibility and the limits of the demo. Prioritize a working transfer and an independently verifiable expiry failure. The brief lists a post-quantum account prompt. Other teams could implement signature verification alone, so demonstrate the extra policy checks separately. Do not claim uniqueness or untested production safety.

## Open questions

Recheck official opening and closing times, eligibility, any AI or prior-work disclosures, scoring weights, starter requirements, public visibility deadline and required submission fields on the organizer site. Only the owner submits.

## Reproducible checks

The [Linux build](https://github.com/10xAlien/noha/actions/runs/49951668107) passed with an obsolete action runtime warning. The [workflow](../../.github/workflows/check.yml) now pins the commits behind [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1), [setup-node v7.2.0](https://github.com/actions/setup-node/releases/tag/v7.2.0) and [setup-uv v10.4.2](https://github.com/astral-sh/setup-uv/releases/tag/v10.4.2). Each action declares Node 24. The project keeps its own Node, uv, Python, Rust and CLI pins. Remote caches and checkout credential persistence are disabled. The job requires read access only.
