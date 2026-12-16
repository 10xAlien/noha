# Optional EEGNet comparison

**The linear metric performed better at every probe length by equal error rate.** For 20-second probes EEGNet rejected 36 of 48 genuine comparisons and accepted 3 of 720 impostor comparisons. The linear metric rejected 14 and accepted 6 on those same trials. The lower false accept count for EEGNet came with too many false rejections to justify replacing the linear encoder. This experiment has no connection to accounts, keys, liveness decisions or spending.

## Results on 16 held-out participants

The [EEGNet report](report.json) and [linear report](../metrics/metric.json) give rates as fractions. Each method has a separate threshold for each duration, chosen for an empirical false accept rate (FAR) of at most 1% on calibration participants. FAR and false reject rate (FRR) below use those frozen thresholds. Equal error rate (EER) describes where the two error curves cross on the test set.

| Probe | Genuine / impostor | EEGNet EER | EEGNet FAR | EEGNet FRR | Linear EER | Linear FAR | Linear FRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 s | 240 / 3,600 | 17.53% | 0.89% | 85.83% | 8.33% | 1.00% | 51.25% |
| 12 s | 80 / 1,200 | 15.00% | 0.50% | 78.75% | 5.00% | 0.83% | 27.50% |
| 20 s | 48 / 720 | 14.58% | 0.42% | 75.00% | 4.17% | 0.83% | 29.17% |
| 60 s | 16 / 240 | 13.75% | 0.00% | 68.75% | 3.33% | 1.25% | 18.75% |

EEGNet's 20-second bootstrap intervals were 8.19–31.25% EER, 0–0.83% FAR and 58.33–89.58% FRR. The evaluation resampled whole probe subjects 1,000 times with replacement, holding the enrolled gallery, training and calibration fixed. The intervals use the 2.5th and 97.5th percentiles. Repeated probes share participants and enrollment templates. Zero observed false accepts in 240 minute-long comparisons cannot establish zero risk.

The linear results were already available when this experiment was designed. This is a retrospective comparison with one seed and a small cohort. Test participants were excluded from fitting and threshold selection. Training loss fell from 4.876 to 2.985, but the learned representation generalized poorly. Equipment, contact and motion can remain similar across these same-visit recordings. This comparison provides no evidence about long-term stability, genuine live users or a Muse headset. See the [separate cross-month study](../VISITS.md) for other models.

## Reproduce on macOS arm64 with a CPU

The [version pins](requirements.txt) capture the isolated Python 3.12.13 environment, including Braindecode 2.1.0 and [matching torch and torchaudio 2.11.0](https://pytorch.org/get-started/previous-versions/). Use the root of this repository. The paths below keep package installation separate from the normal project environment. Other platforms may require different CPU wheels.

```sh
uv --cache-dir .cache/uv venv --python 3.12.13 .cache/deep
uv --cache-dir .cache/uv pip install --python .cache/deep/bin/python -r ml/deep/requirements.txt
uv --cache-dir .cache/uv pip check --python .cache/deep/bin/python
export PYTHONPATH=services/neuro:.
export MPLCONFIGDIR="$PWD/.cache/deep-mpl"
export XDG_CACHE_HOME="$PWD/.cache/deep-runtime"
.cache/deep/bin/python -m unittest ml.deep.checks
.cache/deep/bin/python -m ml.deep.experiment
```

The checks use synthetic inputs and the recorded aggregate report. A second full training and evaluation run on this machine matched every reported epoch loss and measurement at the stored precision.

The experiment uses the [public PhysioNet EEGMMIDB release](https://physionet.org/content/eegmmidb/1.0.0/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [attribution and preparation](../../data/README.md). Missing EDFs are fetched into the ignored public data cache. The loader verifies SHA-256 and rebuilds the four-channel FIFs. The only experiment output is an aggregate report. Weights, embeddings, individual scores and templates remain in memory.

## Fixed protocol

1. Reuse the [linear model split](../MODEL_CARD.md). Exclude the demo and pilot participants S001–014. Fit on S015–046, calibrate on S047–058 and evaluate on S059–074. Load the first minute of R01 (eyes open) and R02 (eyes closed) from AF7, AF8, T9 and T10 at 160 Hz.
2. Convert volts to microvolts. Apply a fourth-order 1–40 Hz Butterworth bandpass forward and backward independently in each disjoint four-second window. Keep the source reference. Divide all windows by a single root mean square computed on training data only and clip to ±6.
3. Use the 16 output coordinates of [Braindecode EEGNet](https://braindecode.org/stable/generated/braindecode.models.EEGNet.html) as a learned vector. The 6,304-parameter model takes four channels by 640 samples. Dropout and batch normalization momentum are both 0.1. All other architecture settings use the pinned defaults, including the unconstrained final layer deprecated in this release. Participant IDs only pair the training windows and score the trials.
4. Train with [supervised contrastive loss](https://arxiv.org/abs/2004.11362) at temperature 0.1. Each batch draws 16 people with three windows from each run per person. Each anchor has five same-person positives and 90 negatives, with the anchor itself excluded. Every training window appears once per epoch. Use a single CPU thread, deterministic algorithms, seed 1729, AdamW with initial learning rate 0.003, weight decay 0.01 and a cosine schedule over 24 epochs of 10 batches. Use the final epoch with no tuning on the evaluation results.
5. Freeze dropout and batch normalization. Use the [shared cosine scoring](../eval/baseline.py) and [subject bootstrap](../eval/metric.py). Normalize each embedding, average and renormalize the 60 seconds of R01 for enrollment, then do the same for disjoint R02 probe groups. Calibrate each duration before accessing the test cohort. The random seed and software pins aid replication. Cross-platform numerical agreement is unverified.
