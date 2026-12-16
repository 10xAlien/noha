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

The service exposes `GET /health`, `GET /metrics` and `/ws`. Metrics are cohort aggregates from the [offline cross-condition pilot](../ml/MODEL_CARD.md), separate from the displayed recording. A missing report yields an empty measurements object. Each WebSocket starts at the first complete two-second window of S001R01 and advances by one second. Windows loop within the file. Only replay labels and aggregate measurements leave the engine.

- `eeg.quality` reports the fraction of consecutive samples with different values and the mean across channels. This simple flatline indicator cannot measure electrode contact or distinguish movement from signal.
- `eeg.bands` reports integrated one-sided power in µV² after demeaning and applying a Hann window. Intervals include the lower bound and exclude the upper bound. Delta covers 1–4 Hz, theta 4–8 Hz, alpha 8–13 Hz, beta 13–30 Hz and gamma 30–40 Hz.

No liveness, identity or spending decisions are made in this stream.

## Data attribution

The replay contains information from Gerwin Schalk's [EEG Motor Movement/Imagery Dataset v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/) (2009), available under the [Open Data Commons Attribution License v1.0](https://opendatacommons.org/licenses/by/1-0/). See the [dataset DOI](https://doi.org/10.13026/C28G6P), [BCI2000 publication](https://doi.org/10.1109/TBME.2004.827072) and [PhysioNet platform paper](https://doi.org/10.1038/s44360-026-00096-z).

The repository includes only the baseline subset of the [upstream checksum list](https://physionet.org/files/eegmmidb/1.0.0/SHA256SUMS.txt). To verify it independently, compare `eegmmidb.sha256` with that list filtered to `R01.edf` and `R02.edf` and sorted by the second column.
