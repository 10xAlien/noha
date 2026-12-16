# Offline EEG evaluation

Run from the repository root.

```sh
uv run --group replay python -m ml.eval.baseline
uv run --group replay python -m pytest ml
```

The evaluation downloads any missing public baselines to the ignored [data cache](../data/README.md), verifies source checksums, converts the recordings, and writes [aggregate metrics](metrics/baseline.json). The tests include an exact reproduction check when the cache is populated. Use `-m "not slow"` for offline synthetic checks only.

This first comparison uses fixed features with calibration on separate subjects. See the [model card](MODEL_CARD.md) for the protocol and limitations. The local replay server makes no authentication decisions.
