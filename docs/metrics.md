# EEG verification results

The [weighted model](../ml/WEIGHTED.md) verified **65–67 of 75 owner attempts** about a month after enrollment, up from 51–52 with the earlier mixed model. **10 of 15 enrolled owners passed all five readings**, up from eight. **13–14 of 15 passed both unlock and approval**, up from ten. All three fresh issuances recorded **0 of 1,125 other-person signatures**. The same participants contributed to model comparisons.

The [independent tests](../ml/INDEPENDENT.md) use a stricter cutoff set on a separate development group. On the first Dortmund validation group, 14–16 of 23 enrolled owners verified on both readings and no other person signed. In the next 24 people, Extended verified both readings for 18 and Weighted for 14. All three runs of both models observed zero other-person signatures. The [full import trial](IMPORTED_TRIAL.md) verified 18 local payments. The shorter cap profile admitted other wearers in every Muse 2 run. The browser uses a dedicated headband model for Muse replay.

## Muse S replay

[Muse v7](../ml/MUSE_V7.md) builds one credential at a time from Lab 1. Five independent issuances verified both later challenges for **8/22 field wearers** and **7/22 lab wearers**. Outside the reference group, the results were 4/12 and 5/11 respectively. The rule rejected every usable other-person comparison against those credentials in field (722), lab (840), enrollment (840), HEROIC (1,974) and Ahn (1,995) tests. These counts measure different comparisons, including repeated people.

The [two-date test](../ml/metrics/muse-v7-repeat.json) required four signatures with a backup restore between dates. Three of 21 completed every challenge in all five runs, including 3/15 with distinct dates and enough clean EEG. All 1,528 usable other-person readings were rejected. The study reuses the earlier visits.

Using the same rule for **new HEROIC enrollments** admitted 10/330 usable other-person readings at the screening step. The evaluator stopped before signing. That enrollment route stays disabled. A stricter experimental rule removed the observed matches with 5/22 field, 5/22 lab and 8/20 HEROIC visits verified. Both studies informed calibration. Neither estimates the error rate for future wearers.

[Awake-to-sign](../ml/AWAKE.md) reports separate rolling signal checks. Both policies blocked all 3,505 and 8,415 reviewed starts containing non-wake labels on two cached nights. The deployed policy admitted 82/2,591 and 528/32,391 awake starts. Overlapping windows on two people cannot establish performance across new wearers.

[Muse v6](../ml/MUSE_V6.md) uses only Lab 1 to calibrate the public UNIVERSE group. The same **6/22 field** and **4/22 lab** wearers completed both steps in all five runs, up from 4 and 2 with v5. The 12 field and 11 lab wearers reserved from v6 development contributed 3 and 2 of these successes. Earlier research had used their recordings.

The [guarded replay](../ml/metrics/muse-v6-guard.json) recorded 0/882 wrong field signatures (722 comparisons with usable signals), and 0/840 wrong lab signatures per run. Removing the owner produced one wrong match per setting in the [first test](../ml/metrics/muse-v6.json). A stricter spectrum check removed those matches while preserving all completed pairs. It used the same data. The [single-enrollment follow-up](../ml/metrics/muse-v6-personal.json) verified both steps for 3/12 field and 3/11 lab wearers using two fixed reference groups, with zero observed wrong matches in 412 and 462 usable comparisons. The full-roster replay accepts only pinned public recordings. Live authentication uses its own model.

## Muse 2 replay

[Single-date v5](../ml/MUSE_V5.md) completed **13/20 visits**, including at least one for **9/12 wearers**, every available date for **6/12** and both dates for **4/8** with two returns. All five fresh issuances agreed. Each verified 26/40 owner readings and 0/440 other-person readings. The [full control sweep](../ml/metrics/muse-v5-stress.json) screened 33,562 overlapping HEROIC windows with and without their wearers enrolled and 1,366 Ahn windows. No wrong pair crossed the challenge threshold. All later HEROIC visits are development data.

The [cohort transfer](../ml/metrics/muse-v5-transfer.json) enrolled 20/22 in UNIVERSE Lab and 21/22 for Wild. Two lab and four field visits passed both checks in every run. The wrong-wearer counts were 0/840 and 0/882 including signal refusals. A separate [one-person comparison](../ml/metrics/muse-portable.json) verified 1/840 usable wrong lab readings and 1/722 usable wrong field readings per run. Its [stricter follow-up](../ml/metrics/muse-quorum.json) recorded zero wrong signatures and zero complete owner visits. Both experiments remain outside the app’s signing routes.


[Single-date v4.2](../ml/MUSE_V4_2.md) verified both steps on **11 of 20 return visits**, up from 7. **Eight of 12** completed at least one date, **four of 12** completed every available date and **three of eight** completed both dates. Across all five fresh credential sets, Visit 4 accounted for six successes and Visit 5 for five. The model used only Visit 2 for fit and enrollment. Candidate selection included analysis of these return recordings.

The independent [UNIVERSE Muse S benchmark](../ml/WEARABLE_DATES.md) includes 22 people returning 3–16 days later. The [fixed window](../ml/metrics/muse-v4.2-universe.json) supported ten enrollments and two successful pairs, with 0/420 wrong signatures per run. The [longer window](../ml/metrics/muse-v4.2-universe-extended.json) supported 20 enrollments and two successful pairs, with 0/840 wrong signatures. An [exploratory alternating split](../ml/metrics/muse-v4.2-universe-interleaved.json) gave 4/22 complete pairs and 0/840 wrong signatures. All three tests used the same people. Use `make eval-muse-universe` for the chronological and exploratory splits.

[Single-date v4.1](../ml/MUSE_V4_1.md) fits and enrolls with Visit 2 only. **Four of 12** passed both checks on every available return date. **Three of the eight with two return dates** completed both. Each run verified 14 of 40 owner signatures. Ten readings lacked 24 clean intervals, and 16 more failed signal screening. No other person signed in 440 full comparisons, 440 omitted-wearer comparisons, 1,224 external attempts or 7,248 additional excerpt comparisons per run. This is a development cohort. Repeat with `make eval-muse-v4-1`.

The [v4.1 independent one-date study](../ml/MUSE_INDEPENDENT.md) refits the same algorithm on each site's first-day EEG. Both steps passed for 3/16 on month-apart caps, 10/24 on long-term caps and 0/15 on same-day Muse 2. Incorrect signatures were 0/1,976 per run. Reproduce with `make eval-muse-independent`.

The [default v3.1 profile](../ml/MUSE.md) fits visits 2 and 3 and enrolls on visit 2. All 12 wearers enrolled. Seven to nine days later, **8 of 12 unlocked and signed on at least one date**. Five completed every available date. Three of the eight people with two return dates completed both. Each attempt needs at least 36 clean four-second epochs, with support from two of three disjoint blocks. Run `make eval-muse-v3-1` to reproduce the study.

[Single-date v4](../ml/MUSE_V4.md) uses only visit 2 for calibration and enrollment. Two of twelve wearers completed both steps on both later dates. Run `make eval-muse-v4` for that study.

| Model and test | Owner signatures | Other signatures | Visits with both steps |
| --- | ---: | ---: | ---: |
| [V3.1, full return recordings](../ml/metrics/muse-v3.1.json) | 22/40 | 0/440 | 11/20 |
| [V3.1, omit each wearer from fit and enrollment](../ml/metrics/muse-v3.1.json) | — | 0/440 | — |
| [V3.1, external Muse 2 recordings](../ml/metrics/muse-v3.1.json) | — | 0/1,224 | — |
| [V4.2, full return recordings](../ml/metrics/muse-v4.2.json) | 22/40 | 0/440 | 11/20 |
| [V4.2, omit each wearer from fit and enrollment](../ml/metrics/muse-v4.2.json) | — | 0/440 | — |
| [V4.2, external Muse 2 recordings](../ml/metrics/muse-v4.2.json) | — | 0/1,224 | — |
| [V4.1, full return recordings](../ml/metrics/muse-v4.1.json) | 14/40 | 0/440 | 7/20 |
| [V4.1, omit each wearer from fit and enrollment](../ml/metrics/muse-v4.1.json) | — | 0/440 | — |
| [V4.1, external Muse 2 recordings](../ml/metrics/muse-v4.1.json) | — | 0/1,224 | — |
| [V4, full return recordings](../ml/metrics/muse-v4.json) | 10/40 | 0/440 | 4/20 |
| [V4, omit each wearer from fit and enrollment](../ml/metrics/muse-v4.json) | — | 0/440 | — |
| [V4, external Muse 2 recordings](../ml/metrics/muse-v4.json) | — | 0/1,224 | — |
| [V3, one enrollment day](../ml/metrics/muse-v3.json) | 24/40 | 0/440 | 12/20 |
| [V3, omit each wearer from fit and enrollment](../ml/metrics/muse-v3-unseen.json) | — | 0/440 | — |
| [V3, external Muse 2 recordings](../ml/metrics/muse-v3-controls.json) | — | 0/1,224 | — |
| [V2, one enrollment day](../ml/metrics/muse.json) | 16–17/40 | 0/440 | 8/20 |
| [V2, two enrollment days](../ml/metrics/muse-paired.json) | 19/40 | 0/440 | 9/20 |

Each row reports one run. V3.1, v4, v4.1 and v4.2 gave the same results across five fresh credential sets. Every refusal counts. Of the 440 v3.1 wrong-person comparisons per run, 253 reached key recovery in the enrolled group and 11 in the omission study. All 102 external readings fell below the v3.1 length requirement. We reused visits 4 and 5 to compare candidates. This measures performance on known wearers and recordings.

The historical v3 [wallet run](MUSE_TRANSACTIONS.md) verified 12 local payments and refused eight unlocks. A separate [v3 short-clip test](../ml/MUSE.md#minimum-length-check) found five wrong-person signatures outside that full-recording flow. The expanded tests vary both the start and duration of each window. No wrong-person signatures verified in 16,466 additional v3.1 comparisons or 7,116 additional v4 comparisons per run. These counts include windows refused for insufficient length. Overlapping excerpts are repeated measurements of the same people.

The first headband encoder recovered [30–32 wrong-person test secrets](../ml/metrics/muse-v1-controls.json) per 1,224 comparisons on an [independent Muse dataset](../data/AHN.md). V2 and v3 rejected all 102 complete recordings before key recovery. Nine people informed development. The other 18 supplied 66 comparison recordings. This checks rejection across acquisition protocols. Only HEROIC measures returning headband wearers on separate dates. Zero observed false acceptances leaves the population error rate unknown.

[ROC, DET and time windows](SCORE_CURVES.md) describe same-visit PhysioNet scores. [Awake-to-sign](../ml/AWAKE.md) measures wake decisions separately from identity and payment verification.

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
