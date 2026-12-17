# Within-reading variation and longer enrollment

The [public replay default](../services/neuro/noha/recordings.py) recovered the same signer for **10 of 15 enrolled owners on all five return readings**. Between **13 and 14** owners signed on both the unlock and approval readings. The previous [mixed model](COHERENCE.md) achieved 8 and 10 respectively. The new model uses twice as much enrollment EEG. Return recordings are unchanged.

## Sealed signatures

The [evaluation](eval/extended.py) uses [OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1). Each issuance uses fresh projections, keys and signers. Every comparison gets the correct device key. A pass requires BCH recovery, authenticated seed unwrap, the enrolled public commitment and a verified ML-DSA-44 signature on a fresh challenge. The verifier restores the credential under a different device key before reading 5. Readings 4 and 5 are scored separately, even if reading 4 failed. The paired column counts only people who passed both.

| [Issuance](metrics/weighted.json) | 1 | 2 | 3 | 4 | 5 | Owner / 75 | Other / 1,125 | All five / 15 | Both final / 15 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 13 | 12 | 13 | 15 | 14 | 67 | 0 | 10 | 14 |
| 2 | 13 | 12 | 14 | 15 | 13 | 67 | 0 | 10 | 13 |
| 3 | 13 | 12 | 13 | 14 | 13 | 65 | 0 | 10 | 13 |

All five readings came from one visit about a month after enrollment. Counting the person who failed enrollment gives 10/16 for all five, 13–14/16 for both and 65–67/80 scheduled owner signatures. Every participant supplied probes. One owner attempt and 14 other-person attempts per issuance failed quality screening. Among usable comparisons the counts were 65–67/74 and 0/1,111. Repetition reuses the same signals and does not increase the number of people.

## What changed

The [Margin profile](MARGIN.md) reweighted 14 feature groups using development participants and kept enrollment at four minutes in total. It recovered 57–58/75 owner signatures. [Extended](../services/neuro/noha/extended.py) uses minutes 1 and 2 of each eye condition in both first-day sessions, eight minutes in total, and trims extremes before pooling. At an exploratory cutoff of 0.92, [three issuances](metrics/extended.json) recovered 63, 63 and 62 owner signatures, 9–10 owners on all five and 11–12 on the final pair. Both profiles recorded zero other-person signatures per issuance. Model comparisons vary both the features and the cutoff, so the change in acceptance cannot be attributed to duration alone.

[WeightedEncoder](../services/neuro/noha/weighted.py) uses the same 14 margin branches and frozen weights as ExtendedEncoder. Each day-one session pairs two minutes per condition and must contain at least 20 aligned clean four-second intervals. The sessions are processed independently. Each later attempt uses one minute per condition and requires at least ten clean intervals.

Within each branch, let d be the number of projected coordinates. Compute the per-coordinate population standard deviation of the clean projected unit vectors across the current recording. Multiply that standard deviation by √d, floor it at 0.2 and take its square root. Multiply the branch center by this vector, then normalize to unit length. This gives more weight to coordinates with measurable variation. The statistic is computed inside each enrollment session and each probe. It never sees other users or another day.

The center at enrollment trims the lowest and highest floor(0.16 × clean interval count) values of each coordinate, as in ExtendedEncoder. At verification it uses the arithmetic mean. Only at enrollment, apply sign(x) × |x|^0.6 to each adjusted coordinate, then normalize the branch again. This compresses extreme coordinate values. Scale each branch by the square root of its fixed cosine weight and concatenate. This produces one 1,347-dimensional unit vector for each accepted recording.

## Selection and cutoff

Training subjects 01–32 from OpenNeuro ds004148 determine the frozen transforms and cosine weights. Calibration participants 33–44 supplied full enrollment and session 3 minutes 1 and 2. We explored dispersion scaling, branch amplitude, signed powers, within-session variation and cross-session agreement. We ranked parameter combinations using lower-tail genuine scores and upper-tail other-person similarities on the calibration group, retaining separate enrollment sessions. The evaluation cohort was used earlier, and comparisons of candidate aggregate results influenced model selection. The reported results are exploratory.

The [calibration script](eval/weighted_calibration.py) uses the 11 valid enrollments among the 12 calibration participants. For each of three independent helper draws, each owner has 22 scheduled other-person comparisons. Across the 242 scheduled comparisons per draw, 231 had usable data. The 1% target permits at most two usable other-person strengths per draw to reach the cutoff. The third-highest other-person strengths in those draws were 0.855257527254089, 0.8475496766070292 and 0.8086673257773417. Taking the next strictly higher hundredth above the largest of the three yields **0.86**. See [the snapshot](metrics/weighted-calibration.json).

An earlier projected threshold of 0.83 admitted four, three and two calibration strengths respectively. We excluded this lower threshold. Its helper diagnostics on participants 45–60 gave 67, 67 and 69 owner passes and zero other-person passes per issuance. Ten, ten and eleven owners passed all five checks. Thirteen, fourteen and fourteen passed both final checks.

These are development strength checks, one input to the sealed decision. They are distinct from the zero observed other-person signatures on the 16-person comparison roster. The [independent evaluations](INDEPENDENT.md) use a different recording system, channel centering and a stricter cutoff. No offline result establishes zero risk or live headset performance.

## Helper diagnostics at 0.86

All 16 people in 45–60 contributed return probes and 15 enrolled. The [diagnostic snapshot](metrics/weighted-diagnostics.json) records the number of probes meeting the helper cutoff and landing inside the 30-bit BCH radius of a known zero codeword. No signatures or transactions were created in these diagnostics. All 75 owner and 1,125 different-person slots are counted, including one unusable owner and 14 unusable different-person comparisons each time.

| Draw | Owner passes | Other passes | All five / 15 | Both final / 15 | Maximum other strength |
| --- | --- | --- | --- | --- | --- |
| 1 | 65/75 | 0/1,125 | 10 | 13 | 0.7653 |
| 2 | 65/75 | 0/1,125 | 10 | 13 | 0.8015 |
| 3 | 64/75 | 0/1,125 | 9 | 12 | 0.7954 |

Local calibration reruns use new helper randomness. They leave the fixed runtime cutoff unchanged.

```sh
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.eval.weighted_calibration
make eval-weighted
make eval-extended
make eval-margin
```
