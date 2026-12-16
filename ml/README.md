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
