"""Synthetic lab cap tests and one optional offline replay. Never fetch during tests."""

import json
from pathlib import Path
from typing import cast

import numpy as np
import pytest
from noha.cap import BLOCK, CHANNELS, FEATURES, CapEncoder, Mask, features
from noha.encoder import Matrix, normalize

from data import visits
from ml.eval import cap as evaluation
from ml.train import cap


def test_spectrum_ignores_reference_and_stays_within_the_block() -> None:
    rng = np.random.default_rng(214)
    x = rng.normal(0, 1e-5, size=(CHANNELS, BLOCK * 3))
    original = features(x)
    assert original.shape == (3, FEATURES)
    common = rng.normal(0, 2e-5, size=x.shape[1])
    np.testing.assert_allclose(original, features(x + common), atol=1e-10)
    x[:, BLOCK:] *= 3
    np.testing.assert_array_equal(features(x)[0], original[0])


def test_invalid_signals_fail_closed() -> None:
    x = np.random.default_rng(1).normal(0, 1e-5, size=(CHANNELS, BLOCK))
    for invalid in (
        x[:4],
        x[:, 1:],
        x * 1e7,
        x * np.nan,
        x * 0,
        np.tile(x[0], (CHANNELS, 1)),
    ):
        with pytest.raises(ValueError):
            features(invalid)
    x[2] = 0
    with pytest.raises(ValueError, match="Flat"):
        features(x)


def test_projection_is_independent_of_person_order_and_block_order() -> None:
    x = np.random.default_rng(9).normal(size=(10, 2, 3, FEATURES))
    metric = cap.fit(x)
    shuffled = cap.fit(x[::-1, ::-1, ::-1])
    np.testing.assert_allclose(metric.project(x), shuffled.project(x), atol=1e-12)
    with pytest.raises(ValueError):
        cap.fit(x[:, :1])
    with pytest.raises(ValueError):
        cap.fit(x * np.nan)


def test_paired_enrollment_matches_average_of_three_probe_blocks() -> None:
    rng = np.random.default_rng(31)
    x = rng.normal(0, 1e-5, (2 * CHANNELS, BLOCK * 3))
    training = rng.normal(9, 2, (8, 2, 3, FEATURES))
    metrics = (cap.fit(training), cap.fit(-training + 18))
    model = CapEncoder("paired", metrics, {20: 0.3, 60: 0.4})
    raw = tuple(features(condition) for condition in np.split(x, 2))
    blocks = cap.project(metrics, raw)
    assert blocks.shape == (3, 1952)
    np.testing.assert_allclose(np.linalg.norm(blocks, axis=1), 1)
    np.testing.assert_allclose(model.embed(x), normalize(blocks.mean(axis=0)), atol=1e-12)
    np.testing.assert_allclose(model.embed(x[:, :BLOCK]), blocks[0], atol=1e-12)
    with pytest.raises(ValueError):
        model.embed(x[:CHANNELS])
    with pytest.raises(ValueError):
        model.threshold(40)


def test_training_never_requests_the_final_group(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[range, bool]] = []
    rng = np.random.default_rng(4)

    def fixture(subjects: range, *, closed: bool) -> Matrix:
        calls.append((subjects, closed))
        return rng.normal(size=(len(subjects), 2, 3, FEATURES))

    monkeypatch.setattr(cap, "load_features", fixture)
    model = cap.train("paired")
    assert calls == [
        (group, c) for group in (range(1, 33), range(33, 45)) for c in (False, True)
    ]
    assert all(np.isfinite(model.threshold(seconds)) for seconds in (20, 60))


def test_clean_embedding_preserves_timing_and_ignores_rejected_samples() -> None:
    rng = np.random.default_rng(24)
    x = rng.normal(0, 1e-5, (2 * CHANNELS, BLOCK * 3))
    metric = cap.fit(rng.normal(9, 2, (6, 2, 3, FEATURES)))
    model = CapEncoder("paired", (metric, metric), {})
    valid = np.ones(15, dtype=bool)
    np.testing.assert_array_equal(model.embed_clean(x, valid), model.embed(x))

    # The middle block has just one usable epoch. The last has a hole in its middle.
    valid[[5, 6, 7, 8, 12]] = False
    clean = model.embed_clean(x, valid)
    damaged = x.copy()
    damaged[:, ~np.repeat(valid, BLOCK // 5)] = np.nan
    damaged[:, BLOCK : 2 * BLOCK] = 1e5
    np.testing.assert_array_equal(model.embed_clean(damaged, valid), clean)

    # Fourteen intact 2 s frames remain in the last block, seven on either side.
    streams: list[Matrix] = []
    for stream in np.split(x[:, -BLOCK:], 2):
        referenced = (stream - stream.mean(axis=0)) * 1e6
        frames = np.stack(
            [referenced[:, s * 160 : (s + 2) * 160] for s in (*range(7), *range(12, 19))],
            axis=1,
        )
        tapered = (frames - frames.mean(axis=-1, keepdims=True)) * np.hanning(320)
        power = np.log(np.abs(np.fft.rfft(tapered)[..., 8:72]) ** 2).mean(axis=1)
        streams.append(metric.project(power.reshape(FEATURES, 4).mean(axis=1)))
    last = normalize(np.concatenate(streams))
    expected = normalize(model.embed(x[:, :BLOCK]) + last)
    np.testing.assert_allclose(clean, expected, atol=1e-12)
    valid[0] = False
    for bad in (valid, valid[1:], cast(Mask, np.ones(15, dtype=np.uint8))):
        with pytest.raises(ValueError):
            model.embed_clean(x, bad)


@pytest.mark.slow
def test_reproduce_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    for manifest in (visits.MANIFEST, visits.CLOSED_MANIFEST):
        for row in manifest.read_text().splitlines():
            if not (visits.CACHE / Path(row.split()[1]).name).exists():
                pytest.skip("Local cap recordings unavailable")

    def fail_fetch(*args: object) -> None:
        pytest.fail("Missing or corrupt file")

    monkeypatch.setattr(visits, "fetch", fail_fetch)
    assert evaluation.report() == json.loads(evaluation.OUTPUT.read_text())
