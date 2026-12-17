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

### New replay enrollments

The [mixed spectral model](COHERENCE.md) joins the previous joint encoder with multitaper and Hann features. New enrollments use this pinned model. Existing joint credentials keep their original encoder. See [all five return readings](metrics/mixed.json) and the [reproduction commands](COHERENCE.md#reproduce).

## Further tests

- `make eval-phase` verifies the [shape and phase encoder](PHASE.md) with five readings after enrollment. `make eval-paced` compares [short checks](PACED.md) and the same-claimant pair. `make eval-consensus` evaluates [robust pooling](CONSENSUS.md) under the earlier encoder.
- `make eval-longterm` tests [transfer to a separate study](LONGTERM.md). `make eval-holdout` applies one [frozen adjustment](HOLDOUT.md) on a reserved group. Run `make eval-storage` afterward for a genuine-only [encrypted file exercise](../docs/LOCAL_VAULT.md). These experiments use different montages and cohorts. Avoid combining their counts.
- New measurements stay in ignored `*.local.json` files. Each randomized issuance can change decisions. Historical snapshots are kept for reproducibility.
