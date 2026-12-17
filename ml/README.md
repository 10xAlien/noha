# Offline EEG evaluation

Run from the repository root.

```sh
export PYTHONPATH=services/neuro:.
uv run --group replay python -m ml.eval.baseline
uv run --group replay python -m ml.train.metric
uv run --group replay python -m ml.eval.metric
uv run --group replay python -m pytest ml
```

The evaluation downloads any missing public baselines to the ignored [data cache](../data/README.md), verifies source checksums, converts the recordings, and writes [aggregate metrics](metrics/baseline.json). The tests include an exact reproduction check when the cache is populated. Use `-m "not slow"` for offline synthetic checks only.

Training exports a small [JSON model](models/metric-v1.json) with shared coefficients and duration-specific thresholds. Skip training to evaluate the included model. The [paired comparison](metrics/metric.json) reports the learned projection and fixed-feature reference separately for a new held-out cohort and the historical pilot. The [model card](MODEL_CARD.md) explains the protocol and limitations.

See the [one-month evaluation](VISITS.md) for a separate dataset and chronological comparison. It uses the same trial definitions with different acquisition hardware and a longer interval.

Use `make eval-visits` for the original transfer study and the [exploratory longitudinal model](PERMANENCE.md). `make eval-recovery` measures actual signatures from enrolled credentials on both datasets. See the [recorded experiment](RECOVERY.md) for failure counts. A fresh randomized projection may change recovery results.

The [Braindecode EEGNet experiment](deep/README.md) has a separate pinned CPU environment. It exports aggregate measurements only. Its higher equal error rate and high false rejection rate kept it out of the experimental signer.

## Repeated verification after one month

Run `make auth-crossday` for a fresh offline verification with a backup restore. Run `make eval-crossday` to compare repeated signatures, wrong-person controls and longer readings with fresh projections. See the [protocol and recorded results](CROSSDAY.md). The [four-position encoder](LONGITUDINAL.md), [joint encoder](JOINT.md), [lab-cap encoder](CAP.md) and [vault profiles](DRIFT.md) have separate development notes. The [replay API](../docs/CROSSDAY_METRICS.md) shows checked-in historical counts only.

### Replay enrollment profiles

The [replay engine](../services/neuro/noha/recordings.py) selects a profile when a vault is created. Existing joint and mixed credentials retain their original encoder and cutoff through restore and reissue.

| Input | New enrollment | Return reading |
| --- | --- | --- |
| [Public OpenNeuro ds004148](../data/README.md#additional-minutes-for-cross-day-authentication) | [Weighted](WEIGHTED.md), two first-day sessions with 120 seconds per eye condition in each, cutoff 0.86 | One minute per condition |
| [Imported recordings](../docs/RECORDINGS.md#use-two-of-your-own-visits) | [Margin](MARGIN.md) at 60 seconds or Extended at 120 seconds per condition in each reading, Dortmund cutoff 1.35 | One minute per condition |

Both profiles use the [mixed spectral projections](COHERENCE.md) and [14 learned weights](MARGIN.md#model-fitting). Long enrollment requires at least 20 of 30 aligned four-second intervals per enrollment session. For each feature it trims the lowest and highest 16% of retained values, rounding the count down, then averages the rest. Return readings need at least 10 of 15 intervals. The shorter profile subtracts each channel’s mean within each interval and requires at least 10 of 15 intervals at enrollment too.

Run `make eval-weighted` to repeat the [public replay evaluation](WEIGHTED.md). Across three fresh issuances the owner signed 65–67/75 times and others signed 0/1,125 times.

Run `make eval-extended` for the [unweighted enrollment comparison](metrics/extended.json). Fifteen of 16 people enrolled. Three fresh issuances verified **63, 63 and 62 of 75 owner attempts** and **0 of 1,125 other-person attempts** each. Eleven or twelve owners verified on both final readings. This evaluation reuses the original study participants and five readings from a single return visit. `make eval-margin` repeats the [earlier short enrollment experiment](MARGIN.md) with its original within-study cutoff.

### Independent lab and headset recordings

The [independent study](INDEPENDENT.md) tests short and long enrollment profiles at a cutoff fixed on a separate Dortmund development group. `make eval-dortmund` repeats the lab-cap evaluation several years after enrollment. Between 14 and 16 of 23 enrolled owners verified on both readings. `make eval-heroic` repeats the Muse 2 transfer test. **No enrolled owner verified on all three return dates, and other people signed in every issuance.** Run `make eval-reserved` to compare both long enrollment models on a further 24 people, and `make eval-imported` to check the CSV and local wallet path.

## Further tests

- `make eval-phase` verifies the [shape and phase encoder](PHASE.md) with five readings after enrollment. `make eval-paced` compares [short checks](PACED.md) and the same-claimant pair. `make eval-consensus` evaluates [robust pooling](CONSENSUS.md) under the earlier encoder.
- `make eval-longterm` tests [transfer to a separate study](LONGTERM.md). `make eval-holdout` applies one [frozen adjustment](HOLDOUT.md) on a reserved group. Run `make eval-storage` afterward for a genuine-only [encrypted file exercise](../docs/LOCAL_VAULT.md). These experiments use different montages and cohorts. Avoid combining their counts.
- New measurements stay in ignored `*.local.json` files. Each randomized issuance can change decisions. Historical snapshots are kept for reproducibility.
