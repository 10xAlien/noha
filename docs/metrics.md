# EEG verification results

The [weighted model](../ml/WEIGHTED.md) verified **65–67 of 75 owner attempts** about a month after enrollment, up from 51–52 with the earlier mixed model. **10 of 15 enrolled owners passed all five readings**, up from eight. **13–14 of 15 passed both unlock and approval**, up from ten. All three fresh issuances recorded **0 of 1,125 other-person signatures**. The same participants contributed to model comparisons.

The [independent tests](../ml/INDEPENDENT.md) use a stricter cutoff set on a separate development group. On the first Dortmund validation group, 14–16 of 23 enrolled owners verified on both readings and no other person signed. In the next 24 people, Extended verified both readings for 18 and Weighted for 14. All three runs of both models observed zero other-person signatures. The [full import trial](IMPORTED_TRIAL.md) verified 18 local payments. The shorter cap profile admitted other wearers in every Muse 2 run. The browser uses a dedicated headband model for Muse replay.

## Muse 2 replay

The [guarded wearable model](../ml/MUSE.md) enrolled all 12 people with visit 2 after fitting the shared model on visits 2 and 3. We tested two non-overlapping sets of EEG intervals from each later visit. The [wallet API](MUSE_TRANSACTIONS.md) verified **8 local payments on 20 return dates**. Six people succeeded at least once. Two of the eight with a fifth visit succeeded twice. We confirmed both dates through the browser with participant 5.

| Study | Owners verified | Other people verified | Both steps |
| --- | ---: | ---: | ---: |
| [One enrollment day](../ml/metrics/muse.json) | 16–17/40 | 0/440 | 8/20 visits |
| [Two enrollment days](../ml/metrics/muse-paired.json) | 19/40 | 0/440 | 9/20 visits |
| [Withhold each wearer from model fitting and enrollment](../ml/metrics/muse-unseen.json) | — | 0/440 | — |

These counts repeated over five new credential sets on the same dates. Of the 440 comparisons per run, 231 reached key recovery in the enrolled group and 33 in the omission study. Each refusal counts in the denominator.

The first headband encoder accepted [30–32 wrong-person gate secrets](../ml/metrics/muse-v1-controls.json) per 1,224 comparisons on an [independent Muse dataset](../data/AHN.md). The added signal check rejected all 102 recordings before key recovery. Nine people informed the revision. [All 66 recordings from the other 18](../ml/metrics/muse-controls.json) were rejected. This checks unfamiliar signals under a different protocol. Cross-day owner verification uses HEROIC alone.

## Did the same owners pass every time?

In each of two ten-credential batches, **13 of 15 enrolled owners** passed the final pair on every credential in the month-apart study. In Dortmund, **18 of 24** did so in the first batch and **17 of 24** in the second. These intersections apply within each batch. The [evaluator](../ml/eval/stability.py) checks the same owners across all ten credentials before counting. It issues every credential for a cohort before loading its return EEG and restores the signer before the last reading. No identity-level result is exported.

| Ten fresh issuances per batch | Owner signatures per run | Other signatures per run | Same owners passing every reading in all ten | Same owners passing both final readings in all ten |
| --- | ---: | ---: | ---: | ---: |
| Weighted · [first batch](../ml/metrics/stability.json) | 65–66/75 | 0/1,125 | 10/15 | 13/15 |
| Weighted · [repeat](../ml/metrics/stability-repeat.json) | 65–67/75 | 0/1,125 | 10/15 | 13/15 |
| Extended, reserved Dortmund · [first batch](../ml/metrics/stability.json) | 37–38/48 | 0/1,104 | 18/24 | 18/24 |
| Extended, reserved Dortmund · [repeat](../ml/metrics/stability-repeat.json) | 37–39/48 | 0/1,104 | 17/24 | 17/24 |

Run `make eval-stability` to generate a fresh `ml/metrics/stability.local.json`. Counts can vary. These local random challenges reuse the same days. They measure the effect of generating new credentials, with no additional participants, payments or ledger submissions.

## What each test measures

**Signal matching.** In [PhysioNet EEGMMIDB](../ml/MODEL_CARD.md#held-out-results), the trained metric compared eyes-open enrollment with eyes-closed probes from the same visit. On 16 held-out people at 20 seconds, the frozen threshold accepted 6/720 other-person comparisons (0.83%) and rejected 14/48 genuine comparisons (29.17%). The equal error rate was 4.17% at a separate threshold. Run `make eval` to reproduce the [score report](../ml/metrics/metric.json).

**Vault recovery.** A success requires a signature that verifies under the enrolled ML-DSA-44 key. Other-person attempts receive the correct device factor. Unusable probes count as failed attempts. Counts below describe one issuance or the range per issuance across three runs with fresh credentials.

| Study and recording protocol | Enrolled | Owner verified | Other person verified | Owners passing every step | Reproduce |
| --- | ---: | ---: | ---: | ---: | --- |
| [One month, four positions](../ml/metrics/crossday.json) · three readings | 15/16 | 31/45 | 0/675 | 8/15 | `make eval-crossday` |
| [One month, 61-channel lab cap](../ml/metrics/crossday.json) · three readings | 15/16 | 33/45 | 1/675 | 9/15 | `make eval-crossday` |
| [Sealed joint encoder](../ml/metrics/sealed.json) · five readings | 15/16 | 49–52/75 | 1–3/1,125 | 6–7/15 | `make eval-crossday` |
| [Shape and phase](../ml/metrics/phase.json) · five readings | 15/16 | 56/75 | 2/1,125 | 8/15 | `make eval-phase` |
| [Mixed spectral model](../ml/metrics/mixed.json) · five readings | 15/16 | 51–52/75 | 0/1,125 | 8/15 | `make eval-mixed` |
| [Margin](../ml/metrics/margin.json) · five readings | 15/16 | 57–58/75 | 0/1,125 | 9/15 | `make eval-margin` |
| [Extended](../ml/metrics/extended.json) · five readings | 15/16 | 62–63/75 | 0/1,125 | 9–10/15 | `make eval-extended` |
| [Weighted](../ml/metrics/weighted.json) · five readings | 15/16 | 65–67/75 | 0/1,125 | 10/15 | `make eval-weighted` |
| [Full heartbeat and short check](../ml/metrics/paced.json) · both required | 15/16 | 6/15 pairs | 0/225 pairs | 6/15 | `make eval-paced` |
| [External site, initial group](../ml/metrics/longterm.json) · two returns | 16/16 | 32/32 | 64–65/480 | 16/16 | `make eval-longterm` |
| [External site, reserved group](../ml/metrics/holdout.json) · two returns | 13/13 | 16/26 | 0/312 | 6/13 | `make eval-holdout` |
| [Dortmund, Margin](../ml/metrics/dortmund.json) · two readings | 23/24 | 33–37/46 | 0/1,058 | 14–16/23 | `make eval-dortmund` |
| [Dortmund, Extended](../ml/metrics/reserved.json) · separate group | 24/24 | 37–38/48 | 0/1,104 | 18/24 | `make eval-reserved` |
| [Dortmund, Weighted](../ml/metrics/reserved-weighted.json) · same separate group | 24/24 | 33–34/48 | 0/1,104 | 14/24 | `make eval-reserved` |
| [HEROIC Muse 2, Margin](../ml/metrics/heroic.json) · three return dates | 7/12 | 4–5/21 | 2–3/231 | 0/7 | `make eval-heroic` |

## Reading the results

- [OpenNeuro ds004148](../ml/PHASE.md) supplied two enrollment sessions on one day and one return visit about a month later. Extended and Weighted double first-day enrollment from four to eight minutes. A full return reading pairs 60 seconds of eyes-open and 60 seconds of eyes-closed rest across all five readings. The first nine rows reuse these participants. One person failed enrollment. Including all scheduled owner readings gives 65–67/80 for Weighted and 51–52/80 for Mixed. One owner and 14 other-person opportunities per run lacked sufficient return signal.
- The [paced experiment](../ml/PACED.md) uses 120 seconds of recorded signal for the heartbeat and 40 seconds after restore. The timing is simulated. One other person passed the short check alone and failed the initial heartbeat.
- [OpenNeuro ds007176](../ml/LONGTERM.md) supplied two enrollment visits and two returns, the last after restore. The initial group informed site calibration for a [separate reserved group](../ml/HOLDOUT.md). The groups and thresholds differ. Incomplete dates limit comparisons of elapsed time.
- [Dortmund](../data/DORTMUND.md) uses disjoint groups for calibration, short enrollment and long enrollment. In the long group, two owner and 46 other-person readings per run lacked sufficient signal. Both models verified zero of 1,058 usable other-person attempts. On [HEROIC](../data/HEROIC.md), six owner and 57 other-person attempts were unusable.
- Repeated readings share people and recordings. Zero observed errors in a row cannot establish a zero false-acceptance rate. These tests measure offline verification. Live headset reliability and physical liveness require separate measurements.

Run `make setup` before the commands above. Evaluations download missing [public recordings](../data/README.md) and can require several gigabytes. Fresh randomized credentials can change the counts. The [replay API](CROSSDAY_METRICS.md) reads historical aggregates separately from the current demo.
