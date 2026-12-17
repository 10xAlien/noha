# EEG verification results

The [mixed spectral model](../ml/COHERENCE.md) used for new replay enrollments verified **51–52 of 75 owner attempts** about a month later. Each of three runs observed **0 of 1,125 other-person signatures**. Eight of 15 enrolled owners passed all five readings. Ten passed both final readings. The public laboratory cohort has been reused for model comparison and selection. These results do not establish a zero false-acceptance rate.

The separate shape and phase model verified **56 of 75 owner attempts** and **two of 1,125 other-person attempts** per run. The previous joint model remains available to its existing credentials.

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
| [Full heartbeat and short check](../ml/metrics/paced.json) · both required | 15/16 | 6/15 pairs | 0/225 pairs | 6/15 | `make eval-paced` |
| [External site, initial group](../ml/metrics/longterm.json) · two returns | 16/16 | 32/32 | 64–65/480 | 16/16 | `make eval-longterm` |
| [External site, reserved group](../ml/metrics/holdout.json) · two returns | 13/13 | 16/26 | 0/312 | 6/13 | `make eval-holdout` |

## Reading the results

- [OpenNeuro ds004148](../ml/PHASE.md) supplied two enrollment sessions on one day and one return visit about a month later. Each full reading pairs 60 seconds each of eyes-open and eyes-closed rest. The first six rows reuse these participants. One person failed enrollment. Including all scheduled owner readings gives 51–52/80 for mixed and 56/80 for shape and phase.
- The [paced experiment](../ml/PACED.md) uses 120 seconds of recorded signal for the heartbeat and 40 seconds after restore. The timing is simulated. One other person passed the short check alone and failed the initial heartbeat.
- [OpenNeuro ds007176](../ml/LONGTERM.md) supplied two enrollment visits and two returns, the last after restore. The initial group informed site calibration for a [separate reserved group](../ml/HOLDOUT.md). The groups and thresholds differ. Incomplete dates limit comparisons of elapsed time.
- Repeated readings share people and recordings. Zero observed errors in a row cannot establish a zero false-acceptance rate. These tests measure offline verification. Live headset reliability and physical liveness require separate measurements.

Run `make setup` before the commands above. Evaluations download missing [public recordings](../data/README.md) and can require several gigabytes. Fresh randomized credentials can change the counts. The [replay API](CROSSDAY_METRICS.md) reads historical aggregates separately from the current demo.
