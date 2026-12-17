# Muse v4 · One date for calibration and enrollment

The [v4 evaluator](eval/muse_v4.py) tests whether a Muse 2 credential can use **one date per wearer for both the shared model and the vault**. The [v3.1 default](MUSE.md) fits two dates and enrolls on one.

## Run

The original v4 study is archived. New single-date credentials use [v4.2](MUSE_V4_2.md) through `make muse-local`.

```sh
make eval-muse-v4
```

Use the [HEROIC](../data/MUSE.md) and [Ahn](../data/AHN.md) public recordings for the benchmark. The evaluator verifies the [manifest](models/muse-v4.json), writes `ml/metrics/muse-v4.local.json` and exits with an error if another person signs. It issues random offline ML-DSA challenges. No payment or ledger transaction is involved.

The original v4 browser test enrolled person 5, unlocked with Visit 4 A and signed with Visit 4 B. The test restored the vault and repeated both checks on Visit 5. The same signer verified all four readings in the replay adapter. Each existing credential selects its original acquisition, model and threshold from the authenticated vault helper. Failure stops that challenge. There is no fallback model.

## Measured results

All 12 wearers enrolled. In [five fresh sets of vaults](metrics/muse-v4.json), the same **two of 12** completed unlock and approval on both return dates. The paired calibration remains the default. The v4 results measure one-date feasibility for a subset of this population.

| Full readings, per run | Owner signatures | Both steps | Other wearers signing |
| --- | ---: | ---: | ---: |
| Visit 4 | 5/24 | 2/12 | 0/264 |
| Visit 5 after restoring the vault | 5/16 | 2/8 | 0/176 |
| Total | 10/40 | 4/20 | 0/440 |

Of the 40 owner attempts, 24 stopped at the signal checks and six failed recovery. The evaluator attempts B even when A fails. A completed date requires the same wearer to sign on both independent readings. Five issuance runs measure stability of the vault helper on the same recordings.

| Control, per run | Full recordings | First and last 24 epochs | Center 24 epochs | First, center and last 32 epochs |
| --- | ---: | ---: | ---: | ---: |
| Other enrolled wearers | 0/440 | 0/616 | 0/308 | 0/924 |
| Refit without the probe wearer | 0/440 | 0/616 | 0/308 | 0/924 |
| Ahn development group, nine people | 0/432 | 0/744 | 0/372 | No longer readings |
| Ahn comparison group, 18 people | 0/792 | 0/1,536 | 0/768 | No longer readings |

The 102 external recordings and their excerpts all stopped at signal screening. The study protocols differ, so this measures a combination of recording conditions and identity. Among omitted wearers, two full readings and 13 excerpts reached the key-recovery step. Each faced 11 vaults without that person in their fitted model. The short-window counts use distinct starts within each reading. Windows may overlap. They are separate challenges, never an unlock and approval pair. Owner excerpts verified 12/56 at the edges, 7/28 in the center and 25/84 at the longer duration.

## How it works

1. Read A and B of visit 2 only from each of 12 public participants. Each reading requires at least 24 clean four-second epochs across all four sensors. The [capture rule](../data/muse_capture.py) keeps unlock and approval samples disjoint.
2. Extract the seven spectral views separately for A, B and their union. Fit the center, scale, spectral span and ridge directions on the 12 unions. Downweight coordinates with large within-date differences between A and B.
3. For a return reading, compute an alignment with the ridge reconstruction and the agreement between broad and fine spectral responses. Normalize the residual RMS by `sqrt(0.4 + 32/n)` for n clean epochs. Require error at most 1.15 and alignment plus half the agreement at least 0.8 times the error.
4. Measure the standardized spatial spread of the four diagonal constant terms in the log spectrum. Reconstruct each imaginary channel-pair spectrum from its cosine coefficients, then average over 15–40 Hz. Compare the resulting phase pattern with the pattern predicted by the same ridge response. Require normalized spread plus one quarter of the phase cosine plus half the alignment to reach 0.80.
5. Form the 576-component [response](../services/neuro/noha/muse_v4.py) from the signed squared ridge coefficients and the original signal. The 1.85 cutoff is sealed into each credential. Successful recovery must yield the original signer and verify a fresh ML-DSA challenge.

## Model selection and failed candidates

The shared fit uses only visit 2. Development compared signals from visits 1 and 3 and excerpts from the nine-person external development group. A first 12-epoch candidate had strong wrong-person similarities on short and centered clips, including omitted-person and external probes. We rejected that configuration before releasing v4. These screening results were similarity checks, separate from the signed results in the table. We increased the minimum to 24 epochs and the cutoff to 1.85, then tested the entire protocol, including 24- and 32-epoch excerpts.

The comparison reuses a known population and previously examined dates. The reported settings reflect that development history. A new population with repeated dates is needed to measure generalization. Zero observed incorrect signatures in these runs does not establish zero population risk.
