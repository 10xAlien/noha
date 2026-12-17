# External four-visit EEG benchmark

This experiment asks whether two recordings on separate visits can enroll a disposable signer that still verifies on two later visits. It uses new public recordings from a different research group. There is no live capture, liveness challenge, account, ledger operation or wearable validation.

## Protocol fixed before external scoring

The development cohort came from [Wang et al. at Southwest University in China](https://www.nature.com/articles/s41597-022-01607-9). Fit the [joint encoder](JOINT.md) on the first minute per condition of sessions 1 and 3 for participants 01–32 of [OpenNeuro ds004148](https://doi.org/10.18112/openneuro.ds004148.v1.0.0). Change the physical input positions to AF3, AF4, TP7 and TP8, the four selected sites present in both datasets. Keep the same feature extractor, projection fitting and weights. Preserve the original FCz reference.

Set the encrypted helper cutoff solely on participants 33–44 of that same development study. Both enrollment recordings in that study took place on one day. The return recording was about one month later. Use five projection draws per enrollment and the existing [sealed calibration rule](eval/sealed.py) targeting at most 1% empirical acceptance among different people. Finish calibration before any external scoring. Freeze the cutoff for all three runs. No external record contributes to fitting, calibration or model selection.

### External recordings

[Henao Isaza et al.](https://doi.org/10.1016/j.bspc.2026.109484) describe four sessions across roughly two years. Their [project description](https://github.com/OpenNeuroDatasets/ds007176) reports an average of 7.2 months between sessions. The [v1.0.2 metadata](https://s3.amazonaws.com/openneuro.org/ds007176/dataset_description.json) lists the Universidad de Antioquia ethics committee and a CC0 license. This is a separate study with different investigators, equipment and recruitment. No person-level linkage across the two de-identified releases is available or attempted.

The paper describes 43 participants. The public [OpenNeuro ds007176 release](https://doi.org/10.18112/openneuro.ds007176.v1.0.2) has 45 subject directories. Twenty-nine contain four visits with both resting conditions. We fixed a bounded sample of the first 16 such directories sorted by public identifier before examining signals. This convenience sample does not represent all participants.

Use each person's first two visits, V0 and V1, for enrollment. Reopen the sealed record for V2. Before the fourth visit, restore that same signer from an ML-KEM backup under a new device key. The fourth available label is V3 for 11 participants and V4 for five. We rely on the published longitudinal design and visit order. The [sample scan index](https://s3.amazonaws.com/openneuro.org/ds007176/sub-CTR001/ses-V0/sub-CTR001_ses-V0_scans.tsv) provides filenames only. Individual elapsed intervals have not been verified, so the average interval should not be interpreted as any particular participant's delay.

### Input checks

Each visit pairs 60 seconds of eyes-open rest and 60 seconds of eyes-closed rest. Enrollment therefore uses four minutes of signal, and each attempted return uses two. For the external study the [reader](../data/longterm.py) checks the [BrainVision header](https://s3.amazonaws.com/openneuro.org/ds007176/sub-CTR001/ses-V0/eeg/sub-CTR001_ses-V0_task-CE_eeg.vhdr) and a 14,400,000-byte prefix of the multiplexed 1,000 Hz float32 recording. It selects the four named positions and subtracts recorded FCz sample by sample to align with the training study. The [external recording metadata](https://s3.amazonaws.com/openneuro.org/ds007176/sub-CTR001/ses-V0/eeg/sub-CTR001_ses-V0_task-CE_eeg.json) describes a right mastoid reference. Header resolution is 0.1 µV per stored unit. Convert to volts by multiplying by 10⁻⁷ and resample by 4/25 to 160 Hz. The two studies still differ in hardware, preprocessing, study population and elapsed time.

The [manifest](../data/longterm.sha256) records locally computed SHA-256 hashes of each original header, original first-minute prefix, and reduced four-channel float32 sequence, followed by the source path. These pins enable repeat checks. They are not publisher signatures. All 128 source prefixes and all 128 reduced signals have distinct hashes. Keep only the reduced signal in the ignored local cache. The transfer is approximately 1.84 GB on a cold cache, leaving about 123 MB in `data/cache/ds007176`, in addition to the [source-study inputs](../data/README.md#cross-visit-research-data).

Apply the [same quality checks](../services/neuro/noha/crossday.py) to these four positions on each recording. Reject a four-second interval in both conditions if either condition fails. Require at least ten of the fifteen intervals. An unusable enrollment prevents issuance without a retry. Each unusable return counts as a failed attempt against every enrolled signer. People who could not enroll still supply comparison probes for the other signers.

### What a verified signature means

Issue a different random signer, device key and projection for every eligible person and run. The [benchmark](eval/longterm.py) completes all enrollments before loading return probes. Only the device key, encrypted helper and wrapped signer, and original public commitment remain in the local credential. No enrollment vectors are retained by the verifier. Python cannot guarantee physical erasure.

Compare every probe with every enrolled signer, supplying the corresponding correct device key even for comparisons between different people. Each usable attempt must recover a signing key from the sealed record and fresh probe, sign a newly generated transaction-free challenge, match the original public commitment and pass ML-DSA-44 signature verification. This isolates biometric recovery under a supplied device factor. Public replay cannot establish user presence or permission to sign a transaction.

## First external result

The [saved run](metrics/longterm.json) used a cutoff of 1.0899510816921079. Six of 660 different-person helper comparisons on the source calibration cohort met that cutoff. Across the external cohort, every enrollment succeeded and every probe passed the signal-quality checks.

| Independent issuance | Third visit genuine | Third visit wrong person | Fourth visit genuine after restore | Fourth visit wrong person after restore |
| --- | ---: | ---: | ---: | ---: |
| 1 | 16/16 | 32/240 | 16/16 | 32/240 |
| 2 | 16/16 | 32/240 | 16/16 | 33/240 |
| 3 | 16/16 | 32/240 | 16/16 | 32/240 |

**The source cutoff failed to protect the credentials on the external study.** While all 16 people recovered on both later visits, other participants also produced verified signatures in 64–65 of 480 comparisons per issuance (13.33–13.54%). These are successful recoveries under the supplied device factor. The experiment provides no basis for authorizing real transactions. Repeat issuance varies the random credentials and projections while reusing the same recordings. The three runs and the comparisons within them are correlated.

## Reproduce

From the project root with the research dependencies installed, run the following commands. The first may download missing public source and external excerpts. New random projections and disposable credentials can change the counts. The command writes the aggregate output to ignored `ml/metrics/longterm.local.json` and leaves the original snapshot in place.

```sh
export NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.longterm
.venv/bin/python -m pytest -q data/test_longterm.py ml/eval/test_longterm.py
```
