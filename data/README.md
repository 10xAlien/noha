# Public EEG replay

From the repository root, run `make data` or choose baseline recordings explicitly.

```sh
uv run --group replay python -m data.eegmmidb --subjects 1 2 --runs 1 2
uv run --group replay python -m pytest data
```

The converter retrieves public EDF files into the ignored `data/cache/eegmmidb/` directory. It checks SHA-256 before decoding or reusing each download. Each run rebuilds a four-channel FIF with a fresh header, for example `S001R01_raw.fif`. Delete the local cache to clear those files. No recording, personal file import or network streaming is part of this command.

R01 is eyes open and R02 is eyes closed. Both are baseline runs at 160 Hz. The FIF stores volts in AF7, AF8, T9, T10 order. T9 and T10 are replay proxies for the two temporal display channels. They are physically different from TP9 and TP10. See [R5](../docs/research/R5-eeg-sources.md) for montage and session limitations.

## Local replay service

After preparing S001R01, run the service and its tests from the repository root.

```sh
uv run --group replay python -m pytest services/neuro/tests/test_replay.py
uv run --group replay python -m uvicorn noha.replay:create_app --factory --app-dir services/neuro --host 127.0.0.1 --port 8787
```

The service exposes `GET /health`, `GET /metrics` and `/ws`. Metrics include the [offline pilot and paired comparison](../ml/MODEL_CARD.md) and [historical cross-day counts](../docs/CROSSDAY_METRICS.md), separate from the displayed recording. A missing report omits its own fields. Each WebSocket starts at the first complete two-second window of S001R01 and advances by one second. Windows loop within the file. Only replay labels and aggregate measurements leave the engine.

- `eeg.quality` reports the fraction of consecutive samples with different values and the mean across channels. This simple flatline indicator cannot measure electrode contact or distinguish movement from signal.
- `eeg.bands` reports integrated one-sided power in µV² after demeaning and applying a Hann window. Intervals include the lower bound and exclude the upper bound. Delta covers 1–4 Hz, theta 4–8 Hz, alpha 8–13 Hz, beta 13–30 Hz and gamma 30–40 Hz.

Standalone replay makes no liveness, identity or spending decisions. In `make demo-native` a separate child runs one [local signature experiment](../docs/AUTHENTICATION.md). The service repeats its cached `auth.trial` state. No caller can request a signature or start another trial over the socket.

## Data attribution

The replay contains information from Gerwin Schalk's [EEG Motor Movement/Imagery Dataset v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/) (2009), available under the [Open Data Commons Attribution License v1.0](https://opendatacommons.org/licenses/by/1-0/). See the [dataset DOI](https://doi.org/10.13026/C28G6P), [BCI2000 publication](https://doi.org/10.1109/TBME.2004.827072) and [PhysioNet platform paper](https://doi.org/10.1038/s44360-026-00096-z).

The repository includes a subset of the [upstream checksum list](https://physionet.org/files/eegmmidb/1.0.0/SHA256SUMS.txt). To verify it independently, compare `eegmmidb.sha256` with that list filtered to `R01.edf` and `R02.edf` plus `S001R03.edf` and `S002R03.edf`, sorted by the second column. Use `--subjects 1 2 --runs 3` to prepare the separate hand movement recordings for the simulated blink challenge. No identity templates use these runs.

## Cross-visit research data

`make eval-visits` uses Wang et al.'s [OpenNeuro ds004148](https://doi.org/10.18112/openneuro.ds004148.v1.0.0) under [CC0](https://s3.amazonaws.com/openneuro.org/ds004148/dataset_description.json). The [study](https://www.nature.com/articles/s41597-022-01607-9) places session 3 a month after session 1. Session 2 belongs to the first visit and is excluded. Only the channel tables and the first 60 seconds of eyes-open rest per visit are fetched. No questionnaire data is downloaded.

The cache at `data/cache/ds004148/` needs about 880 MB. Each BrainVision binary prefix is a byte range of 60 × 500 × 61 × 4 bytes. Its [header](https://s3.amazonaws.com/openneuro.org/ds004148/sub-01/ses-session1/eeg/sub-01_ses-session1_task-eyesopen_eeg.vhdr) specifies multiplexed floats. The loader verifies locally computed SHA-256 pins for each prefix and [channel table](https://s3.amazonaws.com/openneuro.org/ds004148/sub-01/ses-session1/eeg/sub-01_ses-session1_task-eyesopen_channels.tsv) before extracting AF7, AF8, TP9 and TP10. It converts µV to volts and applies polyphase resampling from 500 to 160 Hz. These are laboratory cap recordings with an FCz reference. Hardware, montage, population and recording conditions differ from PhysioNet and from wearable sensors.

### Additional minutes for cross-day authentication

The [cross-day study](../ml/CROSSDAY.md) adds eyes-closed rest, using the same channel order, units and [binary format](https://s3.amazonaws.com/openneuro.org/ds004148/sub-01/ses-session1/eeg/sub-01_ses-session1_task-eyesclosed_eeg.vhdr). The [acquisition protocol](https://www.nature.com/articles/s41597-022-01607-9) puts both initial sessions on the same day. The repeated probes come from a single return visit. The full cache needs about 4.10 GB for 560 unique one-minute segments and 296 channel tables. The cap arm reuses these bytes with all 61 positions in a fixed name order.

The [native OpenNeuro replay](../ml/README.md#replay-enrollment-profiles) uses Weighted with a cutoff of 0.86. It pairs the first **120 seconds of each eye condition** in each of two first-day sessions, then uses one minute per condition for each return decision. The [enrollment manifest](visits_enrollment.sha256) adds 112 second-minute ranges for participants 33–60 and repeats 56 session 2 channel table pins. For a browser enrollment the local engine fetches only the selected recordings, about 59 MB for enrollment and 15 MB per new return reading.

| Recording | Participants | Purpose | SHA-256 pins |
| --- | --- | --- | --- |
| Sessions 1 and 3, minute 1 | 01–60 | Fit, calibrate or test by identity split | [open](visits.sha256), [closed](visits_closed.sha256) |
| Session 2, minute 1 | 33–60 | Second enrollment on the first day | [repeats](visits_repeat.sha256) |
| Sessions 1 and 2, minute 2 | 33–60 | Extend each first-day session to two minutes per condition | [enrollment](visits_enrollment.sha256) |
| Session 3, minutes 2 and 3 | 45–60 | Additional disjoint return readings | [repeats](visits_repeat.sha256) |
| Session 3, minute 2 | 33–44 | Separate calibration for four-minute pooled return readings | [pooled](visits_pooled.sha256) |
| Session 3, minutes 4 and 5 | 45–60 | Return after discarding enrollment embeddings | [final readings](visits_return.sha256) |

A suffix such as `.m2` is a cache label. The loader requests bytes 7,320,000 through 14,639,999 of the original object, checks the exact Content-Range and digest and resamples only those bytes. The pins are local integrity checks, independent of the recording labels. Every signal segment has a distinct digest. Downloads go to the ignored research cache. No recordings, individualized scores or enrollment material belong in version control.

### Four separate visits

[OpenNeuro ds007176 v1.0.2](https://doi.org/10.18112/openneuro.ds007176.v1.0.2) provides the [initial external cohort](../ml/LONGTERM.md) and [13 reserved participants](../ml/HOLDOUT.md). Separate manifests pin headers, source byte ranges and compact four-position signals. The two cohorts use 232 one-minute excerpts, about 3.34 GB of transfer and 223 MB of retained cache in addition to the original training data. These experiments use AF3, AF4, TP7 and TP8, referenced to FCz. Published visit labels determine enrollment order. A separate `.venv/bin/python -m data.chronology` audit checks available scan dates only. Most intervals lack complete dates.

For the [sequential experiment](../docs/PROOF.md), `prepare_return` populates checksum-verified cache entries before the timing test. It never decodes the probe. The short reader checks the cached bytes again, crops the leading 20 seconds at the native 500 Hz and then resamples that prefix. No resampling filter can read the remainder of the minute.

### Independent lab-cap and Muse 2 studies

The [independent evaluation](../ml/INDEPENDENT.md) tests Margin, Extended and Weighted with the cutoff fixed at 1.35 on the Dortmund development group. The readers select AF7, AF8, TP9 and TP10, preserve the recorded reference and produce paired eyes-open and eyes-closed intervals at 160 Hz.

- [Dortmund Vital Study](DORTMUND.md) provides two recordings per visit for 16 development and 24 validation participants. Their recording years differ by four to six. Run `make eval-dortmund` for this group. A further 24 people supplied [longer enrollment sessions](DORTMUND.md#reserved-cohort-for-longer-enrollment) for `make eval-reserved` and the local wallet import trial.
- [HEROIC](HEROIC.md) provides Muse 2 recordings for 12 participants after duplicate exclusions. Run `make eval-heroic` to enroll from the first visit and test three subsequent dates at home. The [recorded results](../ml/INDEPENDENT.md#heroic-muse-2) include enrollment failures, unusable readings and verified signatures by other people.
