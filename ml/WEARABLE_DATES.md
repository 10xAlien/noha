# Local cross-day headband evaluation

The [wearable evaluator](eval/wearable_dates.py) fits a new cohort using only the first recording date for each person. It tests two readings from each later date against every enrolled signer. This measures how the one-date algorithm transfers after fitting on a new cohort. It produces offline signature challenges and submits no transactions.

The [UNIVERSE reader](../data/universe.py) supplies an independent cross-day Muse S cohort. All 27 participants in the [Ahn Muse 2 cache](../data/AHN.md) have only one recorded date each. The [four-visit ds007176 study](LONGTERM.md) uses laboratory recordings with AF3, AF4, TP7 and TP8. The [other independent datasets](MUSE_INDEPENDENT.md) cover same-day Muse 2 and cross-day laboratory tasks.

## UNIVERSE Muse S

Christoph Anders, Sidratul Moontaha, Samik Real and Bert Arnrich released [UNIVERSE](https://doi.org/10.5281/zenodo.10371068) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The two public ZIP archives contain 24 participant folders. UN_112 and UN_120 lack a second lab recording. For all 22 complete pairs the first raw EEG timestamps put Lab2 **3–16 calendar days** after Lab1.

The [manifest](../data/universe.json) pins the archive, offset, length and SHA-256 digest of each 6 MiB prefix, starting at the local ZIP header of `Raw/Muse/Muse.csv`. The optional download transfers 264 MiB in 44 HTTPS range requests. Each read checks the prefix digest and member name before decompression. The reader ignores a partial final line. It uses the raw EEG fields and sample timestamps in their original order. Marker-only rows supply no samples.

The 256 Hz recordings use a 0–1,650 µV range. The reader subtracts a fixed 825 µV offset, converts to volts and orders the channels as AF7, AF8, TP9, TP10. A partial row keeps its position and invalidates the affected four-second epoch. The reader also rejects an epoch if a channel reaches either rail, an internal clock gap exceeds 250 ms or its timestamp span differs from 1,023/256 seconds by more than 250 ms. Packet timestamps may repeat. A reversed clock or midnight crossover stops the run. The ordinary [signal checks](../data/muse.py) apply to both protocols.

The primary interval starts 60 seconds after the first EEG sample and ends before second 540. It splits complete epochs into consecutive halves before removing failed epochs. The secondary interval starts at the same point and uses all remaining complete epochs in the pinned prefix. It splits the chronological list of usable epochs in half. Each retained epoch enters the encoder independently. Both recording duration and split method change together. The secondary protocol was chosen after reviewing signal quality.

| Acquisition measure | Primary | Secondary |
| --- | ---: | ---: |
| Recorded seconds per visit, based on sample count | 453.8–480.1 | 594.2–1,070.8 |
| Lab1 epochs rejected | 1,129/2,622 | 1,381/4,298 |
| Lab2 epochs rejected | 565/2,620 | 606/4,152 |
| Lab1 with two usable readings | 10/22 | 20/22 |
| Lab2 with two usable readings | 17/22 | 22/22 |
| Sufficient readings on both dates | 9/22 | 20/22 |

Each usable reading needs 24 clean epochs. These counts measure signal availability before signature verification. The first command below fetches missing public prefixes. With the cache prepared, all subsequent commands run locally. The default audit reports acquisition quality. The optional `--evaluate` commands issue new local credentials with v4.2.

```sh
.venv/bin/python -m data.universe --download
.venv/bin/python -m data.universe
.venv/bin/python -m data.universe --extended
PYTHONPATH=services/neuro:. .venv/bin/python -m data.universe --evaluate
PYTHONPATH=services/neuro:. .venv/bin/python -m data.universe --evaluate --extended
.venv/bin/python -m pytest -q data/test_universe.py
```

## Private recording input

Use consented, trusted recordings in a private folder outside version control. Each source is a separate continuous recording in a single NumPy `.npy` file. Supply four rows of finite floating-point **volts**, in the order **AF7, AF8, TP9, TP10**. Columns are consecutive samples at the declared rate. Keep the same hardware, montage, reference, timing protocol and unit conversion across visits. Exclude gaps before preparing these files. File contents cannot establish participant identity, dates, sample rate, electrode names, consent or independence from prior development data.

Create a CSV manifest alongside the recordings with this exact header.

```csv
person,start,source,rate,sha256
```

- `person` is a stable anonymous participant code containing letters, digits, dots, underscores or hyphens.
- `start` is the recording's actual local ISO timestamp, for example `2026-01-15T09:30:00+01:00`. Use a consistent UTC offset per person.
- `source` is a unique file name such as `r001.npy` directly beside the manifest. The loader checks the file before reading it, rejects symbolic links and disables pickle.
- `rate` is an integer sampling rate between 80 and 4096 Hz. Each reading is resampled to 256 Hz in isolation where needed.
- `sha256` is the 64-character lowercase SHA-256 digest of the complete source file. On macOS, `shasum -a 256 r001.npy` prints the digest.

Include at least three people with usable enrollment pairs. Each person needs at least two distinct calendar dates. On every date, supply one or two recordings. Two recordings must have disjoint time intervals within that date. A single recording is divided into two consecutive sets of four-second epochs before any filtering. The second set receives an extra epoch when the count is odd. Partial final epochs are discarded. The evaluator rejects duplicate source IDs, repeated whole signals and repeated clean four-second blocks at float32 precision. These checks cannot detect every edited or time-shifted duplicate.

Each v4.1 reading requires at least 24 clean four-second epochs. This requires at least 192 seconds of clean data per date, or 96 seconds per recording for a pair. Leave extra recording time for quality refusals.

## Run

With the local Python environment ready, run the following from the repository root.

```sh
export PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.wearable_dates "$HOME/headband/visits.csv"
.venv/bin/python -m pytest -q ml/eval/test_wearable_dates.py
```

For a dataset with its own local reader, use `evaluate(records, load, profile=muse_v4_1)`. Each `Recording(person, start, source, rate)` supplies a Python `datetime`, a unique source key and the native sample rate. The callback `load(record)` returns an array of volts with shape `(4, samples)`. It is called once per record. A profile module supplies `OneDayMuse.fit`, `MIN_CLEAN` and `CUTOFF`. Use `wrong_person_signed(result)` to check every run. The CSV command exits with an error if any other person signs.

## Reading the report

The evaluator issues five fresh sets of credentials before it loads any return signals. People who cannot enroll still supply other-person probes. Every usable probe faces the correct device factor for each signer. A success requires a verified ML-DSA signature over a fresh random challenge with the original public commitment. Reading B uses the restored signer and is tested even when reading A fails.

The JSON output contains aggregate counts, model and evaluator hashes, and the fixed cutoff. Raw EEG, source hashes, timestamps, participant IDs, comparison scores and keys stay out of the report. The number of attempts reaching key recovery is the attempt count minus the early refusals. `same_returns_every_run` counts only return dates on which both A and B verified in all five runs. `people_both_days` counts people who achieved this on at least two distinct return dates. The five runs reuse the same recorded signals. Zero observed wrong signatures establishes the result for this study only.
