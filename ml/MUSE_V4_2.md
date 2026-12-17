# Muse v4.2 · Single-date wearable authentication

Enroll from Visit 2 alone. Use a later visit to unlock the vault with reading A and authorize a local payment with reading B. The same sealed credential must recover the enrolled ML-DSA signer twice. Each trial requires at least 24 clean, nonoverlapping four-second intervals per reading.

## Run the local flow

With the [verified HEROIC archive](../data/HEROIC.md) installed, run `make muse-local` and open **Authentication**. Use `NOHA_INSTANCE=10 make muse-local` for a separate preview on port 3010. Noha binds to loopback with testnet disabled. Keep the default participant 5 for the full two-date flow.

1. Choose participant 5 and select **Check signal**, **Continue**, then **Enroll vault**. Enrollment uses A and B from Visit 2.
2. Use **Visit 4 · A** to unlock. Open **Sign a local payment** and review the local instruction. **Approve with your mind** uses **Visit 4 · B**.
3. Restore the encrypted backup from Security. Repeat with **Visit 5 · A** and **Visit 5 · B**. The receipt verifies against the original signer.

| Tested later visits with both signatures | HEROIC replay participants |
| --- | --- |
| Visits 4 and 5 | 2, 5, 11 |
| Visit 4 only | 3, 6, 7 |
| Visit 5 only | 4, 12 |
| No successful pair | 1, 8, 9, 10 |

The table describes observed replays. No participant numbers, file names or dates enter the [encoder](../services/neuro/noha/muse_v4_2.py). Participant 6 has a single return date. Four of twelve wearers passed every available date. Three of the eight with two returns passed both. The increase over [v4.1](MUSE_V4_1.md) comes from people with one successful date.

## How the model works

The calibration cohort consists of 12 Visit 2 recordings. Each wearer contributes two disjoint readings. The algorithm learns how much each spectral feature varies across those readings. Enrollment seals the two resulting vectors with a device key. The authenticated cutoff 1.95 selects the new model when reopening a credential. Existing credentials retain their own acquisition and encoder.

The joint projection combines seven spectral views with a second summary of spatial power, inverse coherence and phase. The second summary keeps three broad cosine coefficients. Both projections must agree on the strongest response. The model rejects high residual error, ambiguous responses and inconsistent phase across enrollment halves.

For a strong upper-band signal the model checks the nine finer coefficients separately. The full-band and high-band responses must agree and reconstruct both spectra. The broad-scale path checks spatial alignment, phase error and high-band reconstruction. Both paths use the same continuous 576-dimensional output and require a verified signature. A candidate with a spatial check alone produced an incorrect signature on three of five fresh credential sets and was discarded.

## What the comparisons measure

| Per credential set | [v4.1](metrics/muse-v4.1.json) | [v4.2](metrics/muse-v4.2.json) |
| --- | ---: | ---: |
| Wearers with at least one complete visit | 4/12 | 8/12 |
| Wearers with every available visit complete | 4/12 | 4/12 |
| Wearers with two successful returns | 3/8 | 3/8 |
| Visits with both checks | 7/20 | 11/20 |
| Owner signatures | 14/40 | 22/40 |
| Other-person signatures | 0/440 | 0/440 |
| Omitted-wearer signatures | 0/440 | 0/440 |
| External Ahn signatures | 0/1,224 | 0/1,224 |
| Shorter and shifted other-person signatures | 0/7,248 | 0/7,248 |

The [HEROIC report](metrics/muse-v4.2.json) counts all 40 readings, including ten below the acquisition floor. Each of five runs issues fresh credentials. A successful visit requires both signatures for the same wearer. The vault is restored before Visit 5. All signatures in the benchmark use offline challenges. The [browser receipts](../docs/MUSE_V4_2_TRANSACTIONS.md) record local payment instructions separately.

HEROIC visits 1 and 3 supplied development examples. We also examined failure patterns and compared candidates on visits 4 and 5. This makes the HEROIC counts development results. Calibration and enrollment never read return signals. The Ahn controls include 102 recordings from 27 other wearers. The omitted-wearer control removes the returning person from both calibration and enrollment before testing against everyone left.

In v4.2, 242 of the 440 full other-person comparisons reached key recovery. Signal screening refused 198. Six people completed Visit 4 and five completed Visit 5.

The [development](metrics/muse-v4.2-stress-development.json) and [return](metrics/muse-v4.2-stress-confirmation.json) scans cover every contiguous slice of at least 24 clean epochs in each reading. They compare the full and omitted-wearer calibrations and include Ahn. Slices overlap. Only wrong-person cosines above 0.65 trigger five fresh signature challenges. The scans count comparisons separately from signed trials. The highest other-person cosine was 0.412 among 90,849 scored development pairs and 0.442 among 85,019 scored return pairs. No slice triggered a signature challenge.

## Independent recordings

[UNIVERSE](https://zenodo.org/records/10371068) provides Muse S recordings 3–16 days apart for 22 wearers. The [reader and acquisition protocols](WEARABLE_DATES.md) pin the source ranges. The benchmark refits the same algorithm on each cohort's Lab 1 data. It tests Lab 2 readings against every issued credential, including signals from people who lacked sufficient data to enroll. The vault reopens from backup before reading B.

The fixed interval and longer capture were specified before scoring identities. We inspected acquisition quality to define the longer capture. A separate exploratory run alternates clean epochs across readings, matching the interleaved HEROIC replay design. The alternating readings share a visit and span the same period. They do not establish chronological performance. We tested both the broad model and the final detail check on this cohort. Model changes were developed on HEROIC. The three protocols reuse recordings and their counts should stay separate.

| Protocol | Enrolled | Both checks in all five runs | Wrong signatures per run | Other-person comparisons reaching recovery |
| --- | ---: | ---: | ---: | ---: |
| [v4.2, fixed eight minutes](metrics/muse-v4.2-universe.json) | 10/22 | 2/22 | 0/420 | 54 |
| [v4.2, longer chronological](metrics/muse-v4.2-universe-extended.json) | 20/22 | 2/22 | 0/840 | 133 |
| [v4.2, exploratory alternating](metrics/muse-v4.2-universe-interleaved.json) | 20/22 | 4/22 | 0/840 | 190 |

On the same files, v4.1 produced [one complete pair in the fixed window](metrics/muse-v4.1-universe.json) and [two with a longer capture](metrics/muse-v4.1-universe-extended.json). Neither comparison produced a wrong signature. Capture length and split strategy affect how many people can enroll. The large difference between enrollment and later success remains the central limitation on Muse S.

The [other cohorts](metrics/muse-v4.2-independent.json) provide a check on transfer. Both readings passed for 2/16 in the month-apart cap study, 7/24 in Dortmund and 0/15 on the same-day Ahn headband. The earlier [v4.1 results](MUSE_INDEPENDENT.md) were 3/16, 10/24 and 0/15. No other person signed in 1,976 comparisons per run. These are offline transfer tests. The browser's separate laboratory cap profile is unchanged.

## Reproduce from local caches

```sh
export PYTHONPATH=services/neuro:.
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
make eval-muse-v4-2
.venv/bin/python -m ml.eval.muse_v4_2 --stress development --verify
.venv/bin/python -m ml.eval.muse_v4_2 --stress confirmation --verify
make eval-muse-universe
.venv/bin/python -m ml.eval.muse_transfer
.venv/bin/python -m pytest -q ml/eval/test_muse_v4_2.py ml/eval/test_muse_transfer.py
```

To repeat the same two chronological UNIVERSE tests with the previous encoder, call `data.universe.evaluate(muse_v4_1, extended=False)` and `data.universe.evaluate(muse_v4_1, extended=True)` with `muse_v4_1` imported from `noha`.

The [pinned protocol](models/muse-v4.2.json) binds the previous signal-processing chain and the new model. The UNIVERSE command requires the [downloaded prefixes](WEARABLE_DATES.md#universe-muse-s). No evaluator submits payments. Observing zero wrong signatures on these samples does not establish a zero false-acceptance rate in deployment.
