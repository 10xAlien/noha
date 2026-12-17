# Muse v4.1 · Unlock and sign after one enrollment date

All 12 HEROIC wearers enrolled on Visit 2. **Four of 12 passed both checks on every available return date**, up from two with [v4](MUSE_V4.md). Eight people had two return dates. **Three of those eight** passed all four readings. One other wearer passed on their only return date. The same people passed in all five credential sets.

## Archived browser flow

New credentials use [v4.2](MUSE_V4_2.md). Restore an existing v4.1 backup to use its original profile. The steps below describe the original trial.

With the [HEROIC archive](../data/HEROIC.md) cached and dependencies installed, run `make muse-local`. This opens [Authentication](http://localhost:3000/?view=authentication) with Stellar disabled. On another instance, add its number to port 3000.

1. Choose **Get started**. Select participant 2, 5 or 11. These examples have recordings on both return dates. All 12 participants remain selectable.
2. Check the signal and enroll with Visit 2. Two disjoint sets of clean intervals seal the local signer.
3. Unlock with **Visit 4 · A**. A different participant's recording should stop at the locked screen. The timer begins only after a valid unlock.
4. Choose **Sign a local payment**. Review the amount and use **Visit 4 · B** for approval. Download the local receipt.
5. Restore the backup in Security. Open Authentication, select **Visit 5 · A** and sign with **Visit 5 · B**. Verify that both receipts name the same signer.

The [browser journal](../docs/MUSE_V4_1_TRANSACTIONS.md) records the instructions. The measurements below use random offline signature challenges. No transaction was submitted to a ledger.

## Full recordings

| [Five fresh issuances](metrics/muse-v4.1.json), per run | Owner signatures | Visits passing A and B | Incorrect signatures |
| --- | ---: | ---: | ---: |
| Visit 4 | 8/24 | 4/12 | 0/264 |
| Visit 5 after restore | 6/16 | 3/8 | 0/176 |
| Total | 14/40 | 7/20 | 0/440 |
| [Original v4](metrics/muse-v4.json) | 10/40 | 4/20 | 0/440 |

The evaluator tests B even when A fails. A successful date requires both readings. All 26 unsuccessful owner attempts stopped at signal screening, including ten below the minimum duration. Of 440 other-person attempts, 154 reached key recovery. None verified. Randomized reissuance repeats the same recordings. It does not expand the population.

## What changed

- [Acquisition](../data/muse_single.py) requires 24 clean four-second intervals per reading. The old acquisition routine retried only below 12. When either set falls short of 24, the new reader discards both sets and scans again, advancing half a second after failed quality checks and four seconds after accepted intervals. It alternates accepted intervals between A and B. The decision uses only timestamps and four-channel quality. One Visit 4 recording increased from 21 to 27 clean intervals in each set.
- [Calibration](../services/neuro/noha/muse_v4_1.py) uses only the two Visit 2 sets per wearer. It retains the seven spectral views from v4, estimates their stability within the date and measures the four-channel spatial pattern across the full band and at 15–39 Hz. Participant numbers, filenames and dates never enter the encoder.
- **Screening** checks the residual outside the learned spectral subspace and the separation of the two strongest ridge responses. It combines spectral strength and phase agreement with spatial distance and alignment. Short readings require a larger joint margin. The signal must pass each check before recovery.
- **Authentication** retains a continuous 576-component response. The signed power of 2.5 emphasizes stronger directions while preserving a contribution from the measured signal. The vault seals a cutoff of 1.90, up from 1.85. A valid unlock requires a verified signature with the original key. Earlier credentials keep their original loader, model and cutoff on restore and reissue. There is no fallback after refusal.

## Other-person controls

| Incorrect signatures per run | Full | First and last 24 | Center 24 | First, center and last 32 |
| --- | ---: | ---: | ---: | ---: |
| Enrollment group | 0/440 | 0/660 | 0/330 | 0/924 |
| Refit without each probe wearer | 0/440 | 0/660 | 0/330 | 0/924 |
| Ahn development | 0/432 | 0/744 | 0/372 | No eligible clips |
| Ahn comparison | 0/792 | 0/1,536 | 0/768 | No eligible clips |

The 7,248 shorter comparisons include overlapping windows and early refusals. One full reading from an omitted wearer reached 11 vaults. All 102 Ahn readings stopped before recovery against HEROIC. Protocol differences can contribute to these refusals.

The [exhaustive audit](eval/muse_v4_stress.py) also scans every contiguous slice of at least 24 clean intervals within each slot. It refits each gallery without the probe wearer as a separate control. It computes cosine similarity only for signals passing screening and challenges only other-person pairs above 0.65. The screen is an audit tool. It cannot unlock a vault.

| Partition | HEROIC slices per gallery | Ahn slices | Other-person scores | Flagged pairs | Incorrect signatures on flagged pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Visits 1 and 3](metrics/muse-v4.1-stress-development.json) | 17,841 | 435 | 59,983 | 0 | No challenges |
| [Visits 4 and 5](metrics/muse-v4.1-stress-confirmation.json) | 15,721 | 931 | 55,374 | 1 | 0/5 |

The highest other-person cosine on the return dates was 0.721345 in the omitted-wearer gallery. All five fresh credentials refused that pair. Most scored pairs received no signature challenge in this audit.

## Validation scope

We compared candidates on familiar recordings. The joint margin followed high other-person similarities in an earlier development candidate. We changed the acquisition retry rule after reviewing short returns. These choices make HEROIC a development result. Zero observed false acceptances does not establish a zero population error rate.

In [independent cohorts](MUSE_INDEPENDENT.md) the same method, refit once on each site's enrollment data, verified both readings for 3 of 16 on month-apart cap recordings, 10 of 24 on long-term cap recordings and 0 of 15 on same-day Ahn Muse 2 recordings. No other person signed in 1,976 attempts per run. A [later comparison](MUSE_V4_2.md#independent-recordings) evaluated v4.1 and v4.2 on the same multi-day UNIVERSE Muse S recordings.

## Reproduce from cached recordings

The [protocol](models/muse-v4.1.json) pins the capture, model and signature code. The main and independent studies require the local archives listed in [data](../data/README.md), [HEROIC](../data/HEROIC.md), [Ahn](../data/AHN.md) and [Dortmund](../data/DORTMUND.md).

```sh
make eval-muse-v4-1
make eval-muse-independent
export PYTHONPATH=services/neuro:. OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.eval.muse_v4_stress development --verify
.venv/bin/python -m ml.eval.muse_v4_stress confirmation --verify
```

Any wrong-person signature fails the corresponding evaluator. The first two commands write aggregate reports in `ml/metrics/*.local.json`. The audit prints JSON. The archived [v4.1 browser receipts](../docs/MUSE_V4_1_TRANSACTIONS.md) record its local authorizations.
