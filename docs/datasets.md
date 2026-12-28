# EEG datasets and licences

## Docker replay

`make demo` uses Richard Sugden’s [HEROIC Muse 2 recordings](https://doi.org/10.5281/zenodo.11493897) (2024), released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [study](https://doi.org/10.1186/s12859-024-05865-9) describes the acquisition protocol. The [reader](../data/heroic.py) verifies the public ZIP before decoding any sessions. The archive contains 86,207,990 bytes and has SHA-256 `f2a54d6ee413aaf5b9ad8027c83f28a1c04384d5e3581c19cc9e4e1c3849be22`.

The [generator](../scripts/browser_replay.py) uses the [single-date reader](../data/muse_single.py) and [Muse v4.2 model](../ml/MUSE_V4_2.md). It selects the eight participants with at least one successful pair of return readings. Visit 2 supplies two enrollment embeddings. The browser checks a later visit's reading A for unlock and reading B for each signature. Each reading has at least 24 clean four-second epochs. The two sets are disjoint and interleaved. The browser requires cosine similarity of at least 0.85 to **each** enrollment embedding. This simplified gate differs from the BCH key-recovery experiment. The selected examples cannot estimate an error rate.

A separate replay uses the Bitbrain Open Access Sleep recording from participant 8, listed below. This participant contributed to wake calibration. The [screen](../ml/eval/awake.py) selected the first 80-second interval with waking labels and 11 eligible pairs of wake estimates, starting at second 422. The [browser](../apps/web/src/lib/browser/replay.ts) checks both margins of every pair against the original headband threshold. This recording demonstrates the wake rule independently of HEROIC. It provides no measurement of the HEROIC participant's current state.

The [replay asset](../apps/web/public/evidence/replay-v1.json) includes derived features, credits and source digests. Both Vercel and Docker serve these same bytes. The browser checks the [manifest](../apps/web/src/lib/browser/replay-manifest.json) before enrollment and unlock. Rebuild with the development environment from `make setup` using the commands below. The readers verify the source files before processing.

```sh
.venv/bin/python -c 'from data import boas; [boas.verified(k, download=True) for k in boas.HASHES if k.startswith("sub-8_")]'
PYTHONPATH=services/neuro:. .venv/bin/python -m scripts.browser_replay
```

## Other walkthroughs

The native replay engine uses a separate public hand-movement recording, `S001R03.edf` from Gerwin Schalk’s [EEG Motor Movement/Imagery v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/) (2009), under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The [loader](../data/eegmmidb.py) verifies its [SHA-256](../data/eegmmidb.sha256). The [simulator](../services/neuro/noha/blink_replay.py) arranges blink-like segments to match a prompt and runs the detector on them. The public browser wallet uses no simulated blink.

The [static walkthrough](../scripts/site_replay.py) replays relative band powers averaged across the four channels from Visit 2 and both halves of Visit 4. Its payment controls are simulated. Regenerate the summaries after caching the verified HEROIC archive with `PYTHONPATH=services/neuro:. .venv/bin/python scripts/site_replay.py`.

## Additional experiments

Each dataset retains its own terms. Apache-2.0 covers the Noha code. We compared every licence below with its publisher on December 28, 2026. The figshare page for the Ahn recordings leaves its licence field empty, so that row follows the README inside the dataset.

| Source and credit | Licence | Use in Noha |
| --- | --- | --- |
| [EEG Motor Movement/Imagery v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/), Gerwin Schalk (2009) | [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) | [Baseline and blink experiments](../data/README.md) use AF7, AF8, T9 and T10. |
| [OpenNeuro ds004148 v1.0.0](https://doi.org/10.18112/openneuro.ds004148.v1.0.0), Wang et al. | [CC0](https://s3.amazonaws.com/openneuro.org/ds004148/dataset_description.json) | [Month-apart enrollment and return readings](../data/README.md#additional-minutes-for-cross-day-authentication) |
| [OpenNeuro ds007176 v1.0.2](https://doi.org/10.18112/openneuro.ds007176.v1.0.2), Henao Isaza et al. | [CC0](https://s3.amazonaws.com/openneuro.org/ds007176/dataset_description.json) | [Four visits and credential restore](../ml/LONGTERM.md) |
| [Dortmund Vital Study, ds005385 v1.0.3](https://doi.org/10.18112/openneuro.ds005385.v1.0.3), Wascher et al. | [CC0](https://s3.amazonaws.com/openneuro.org/ds005385/dataset_description.json) | [Longitudinal lab-cap evaluation](../data/DORTMUND.md) |
| [Consumer- and research-grade EEG v1](https://doi.org/10.6084/m9.figshare.30162868.v1), Minkyu Ahn and Yeeun Lee | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | [Same-day Muse 2 controls](../data/AHN.md) |
| [UNIVERSE](https://doi.org/10.5281/zenodo.10371068), Christoph Anders, Sidratul Moontaha, Samik Real and Bert Arnrich | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | [Muse S lab and field readings](../ml/WEARABLE_DATES.md) |
| [Bitbrain Open Access Sleep, ds005555 v1.1.3](https://doi.org/10.18112/openneuro.ds005555.v1.1.3), López-Larraz et al. | [CC0](https://s3.amazonaws.com/openneuro.org/ds005555/dataset_description.json) | [Wearable wake screening](../ml/AWAKE.md#what-we-measured) |
| [Sleep-EDF Expanded v1.0.0](https://physionet.org/content/sleep-edfx/1.0.0/), Bob Kemp | [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) | [Laboratory wake screening](../ml/AWAKE.md#separate-laboratory-study) |

The PhysioNet experiments use data from [Schalk et al. on BCI2000](https://doi.org/10.1109/TBME.2004.827072) and [Kemp et al. on EEG microcontinuity](https://doi.org/10.1109/10.867928). See also [Pollard et al. on PhysioNet](https://doi.org/10.1038/s44360-026-00096-z).

Native readers cache recordings under `data/cache/`. Keep raw EEG, personal recordings, device secrets and recovery material out of Git. The [metrics](metrics.md) report aggregate outcomes and specify the comparison groups.
