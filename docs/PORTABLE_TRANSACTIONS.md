# Replay backup checks

Two isolated local wallets each began with 500.00 simulated XLM. Synthetic readings unlocked real test signing keys. Each wallet exported before payment, paid Ada once, revoked the outstanding 86.00 XLM agent request without spending it, and exported again. Both verified the payment signature before deletion and after restoration. No ledger submissions or network fees occurred.

## In-memory engine

The 12.50 XLM payment left 487.50 XLM. The same engine refused the original backup and accepted the post-revocation backup.

| UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:06:15.872+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:06:17.878+00:00 | unlock | — | Verified | fd6244dfb6da180b956d7e62c4cbe8bee85162d6fc8a0dcdb2c5eedcec791709 |
| 2026-12-17T21:06:17.879+00:00 | export | — | Completed | — |
| 2026-12-17T21:06:17.881+00:00 | sign | 12.50 | Verified | 1d1b1527b25c15f232aa292d925e611b8a26b03ea2bceb367a493e8b6edb0461 |
| 2026-12-17T21:06:17.882+00:00 | revoke | 86.00 | Completed | — |
| 2026-12-17T21:06:17.882+00:00 | export | — | Completed | — |
| 2026-12-17T21:06:17.882+00:00 | erase | — | Completed | — |
| 2026-12-17T21:06:17.883+00:00 | import | — | Refused (409) | — |
| 2026-12-17T21:06:17.884+00:00 | import | — | Completed | — |
| 2026-12-17T21:06:17.887+00:00 | unlock | — | Verified | 4046fdba1f70ddba5e20de4eaf20c25069428ec38b4dd38aad9dd1c71488fff5 |
| 2026-12-17T21:06:17.887+00:00 | lock | — | Completed | — |

## Protected directory with a test key store

The 17.25 XLM payment left 482.75 XLM. A new engine reopened the directory with the same memory key store. It refused the original backup and accepted the post-revocation backup. The first setup attempt stopped before enrollment because the parent directory was absent. It created no authorization.

| UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:06:28.383+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:06:30.086+00:00 | unlock | — | Verified | 82adfc75f2d25672898a137d9c7e7da3ce4705b290dab49b2cb1d20f0fb46153 |
| 2026-12-17T21:06:30.086+00:00 | export | — | Completed | — |
| 2026-12-17T21:06:30.089+00:00 | sign | 17.25 | Verified | 5e903bb9603b1bf1837f62bd3d041cfc3bdd6ba3f5207f0f74d131fad1f5ef01 |
| 2026-12-17T21:06:30.090+00:00 | revoke | 86.00 | Completed | — |
| 2026-12-17T21:06:30.090+00:00 | export | — | Completed | — |
| 2026-12-17T21:06:30.091+00:00 | erase | — | Completed | — |
| 2026-12-17T21:06:30.092+00:00 | import | — | Refused (409) | — |
| 2026-12-17T21:06:30.093+00:00 | import | — | Completed | — |
| 2026-12-17T21:06:30.096+00:00 | unlock | — | Verified | e195dffe65d86351d47bda22ef3b4bd5472b041debf4ebc5f9596a348cfeee68 |
| 2026-12-17T21:06:30.097+00:00 | lock | — | Completed | — |
