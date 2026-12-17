# Can a fresh EEG probe unlock the enrolled signer?

**The BCH gate rejected none of the matcher's false accepts in this run.** The combined check accepted 3 of 405 comparisons between different people on EEGMMIDB and 80 of 675 on the second dataset. Both checks use the same encoder. Their error rates cannot be multiplied as independent factors. These recovery tests use disposable keys and stay separate from payment approval.

## One recorded run

The [aggregate results](metrics/recovery.json) cover 16 participants per dataset. Enrollment succeeded for 9 on EEGMMIDB and 15 on ds004148. All eight failures came from the enrollment signal quality check. There were no embedding failures, insufficient stable signs or retries. Every probe yielded an embedding.

| Recordings | Comparison | Gate recovered a verified signature | Matcher passed | Both passed |
| --- | --- | ---: | ---: | ---: |
| EEGMMIDB | Same person | 25/27 (92.59%) | 15/27 (55.56%) | 15/27 (55.56%) |
| EEGMMIDB | Different people | 22/405 (5.43%) | 3/405 (0.74%) | 3/405 (0.74%) |
| ds004148 | Same person | 25/45 (55.56%) | 17/45 (37.78%) | 17/45 (37.78%) |
| ds004148 | Different people | 239/675 (35.41%) | 80/675 (11.85%) | 80/675 (11.85%) |

Rates are conditional on successful enrollment. Each enrolled signer is tested against three disjoint 20-second probes from its owner and three from each of 15 other participants, including those who could not enroll. These comparisons share participants, probes and credentials. They are correlated. The operating point and enrollment filters differ from those in the [model card](MODEL_CARD.md) and [one-month evaluation](VISITS.md).

## Procedure

- Freeze [the encoder](models/metric-v1.json) and thresholds trained and calibrated on EEGMMIDB S015–046 and S047–058, respectively. Apply them unchanged to both cohorts.
- For [EEGMMIDB](https://physionet.org/content/eegmmidb/1.0.0/) S059–074, enroll with the first minute of R01 eyes open. Use the first minute of R02 eyes closed for probes. Use AF7, AF8, T9 and T10 at 160 Hz. See [attribution](../data/README.md).
- For [OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1) participants 45–60, use the first minute of eyes-open rest in sessions 1 and 3, [a month apart](https://www.nature.com/articles/s41597-022-01607-9). Resample AF7, AF8, TP9 and TP10 from 500 to 160 Hz. Several conditions change together, including hardware and electrode sites.
- Check enrollment quality over 60 seconds, embed the full minute for matching and embed its three 20-second blocks separately for [gate enrollment](../services/neuro/noha/vault/README.md). Each signer gets a fresh disposable device key, signing seed and random projection. Select 508 stable signs across the three blocks of that single recording.
- For each probe, the [matcher](../services/neuro/noha/matching.py) requires signal quality and a passing 12-second cosine score at seconds 16, 18 and 20, plus a passing full 20-second score. All four checks form one decision.
- To isolate gate behavior offline, try signing a fresh, transaction-free digest for every embeddable probe, including matcher rejects. Supply the enrolled device key each time. Count success only after checking the signer commitment and verifying the ML-DSA-44 signature. A failed probe embedding stays in the denominator as a failed recovery. The combined column requires both decisions on the same trial.

These are public laboratory recordings. The experiment excludes liveness, presence, rate limits, device key protection, headset trials and ledger operations. The observed frequencies cannot establish biometric entropy or the safety of a full authorization flow.

## Run locally

From the repository root after `make setup`, use the included model.

```sh
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
.venv/bin/pytest -q ml/eval/test_recovery.py
.venv/bin/python -m ml.eval.recovery
```

The [evaluator](eval/recovery.py) downloads missing public inputs into the ignored data cache and overwrites the aggregate JSON. It saves no credentials, embeddings or individual outcomes. Fresh random projections can change gate and combined counts between runs. The table records the original run. The tests check accounting and real signing on synthetic controls without downloading recordings.
