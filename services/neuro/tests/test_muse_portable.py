"""Signal-only checks for portable Muse comparisons. Use synthetic voltages."""

import numpy as np
import pytest
from noha import muse
from noha import muse_portable as portable
from noha.encoder import Matrix


def signal(person: int, seed: int, count: int = portable.MIN_CLEAN) -> Matrix:
    # Independent draws share a mixing matrix across captures.
    mix = np.random.default_rng(person).normal(size=(4, 4)) + np.eye(4)
    noise = np.random.default_rng(seed).normal(size=(count, 4, 1024))
    return (mix @ noise) * 5e-6


def test_descriptor_matches_spatial_basis_and_recomputes_each_window() -> None:
    volts = signal(1, 101, portable.MIN_CLEAN + 4)
    rows = portable.epochs(volts)
    for window in (slice(None), slice(1, -3), slice(4, None)):
        expected = portable.transform(volts[window])
        assert expected.shape == (428,)
        np.testing.assert_allclose(portable.summarize(rows[window]), expected, atol=1e-12)
        spatial, *_, power, _ = muse.features(volts[window])
        np.testing.assert_allclose(expected[:100], spatial[20:], atol=1e-12)
        np.testing.assert_allclose(expected[100:140], power[8:], atol=1e-12)


def test_pairwise_matches_are_independent_of_order_and_other_templates() -> None:
    def capture(seed: int) -> Matrix:
        return np.stack([portable.transform(signal(i, seed + i)) for i in range(4)])

    a, b, probes = (capture(seed) for seed in (100, 200, 300))
    verdicts = portable.matches(a[:, None], b[:, None], probes)
    # One matched mixing matrix has insufficient coherence at the minimum length.
    # This pins the stricter boundary as well as every other-person refusal.
    _, coherence = portable.scores(a[1], b[1], probes[1])
    assert -0.072 <= coherence < portable.CUT2
    np.testing.assert_array_equal(verdicts, np.diag([True, False, True, True]))
    for i, (first, second) in enumerate(zip(a, b, strict=True)):
        np.testing.assert_array_equal(portable.matches(second, first, probes), verdicts[i])
        assert portable.matches(first, second, probes[i]) == verdicts[i, i]


def test_spectral_branch_requires_consistent_real_coherence_changes() -> None:
    base = portable.transform(signal(2, 404))
    different = base.copy()
    # A constant offset separates the coherence branch without changing slope.
    bands = different[284:].reshape(9, 16)
    bands[:, 10:] += 0.25
    spectral, coherence = portable.scores(base, base, different)
    assert spectral > portable.CUT1 and coherence < portable.CUT2
    assert portable.matches(base, base, different)
    bands[::2, 1] += 0.30
    assert portable.slope(base, base, different) == pytest.approx(0.30 / np.sqrt(10))
    assert not portable.matches(base, base, different)


def test_coherence_branch_compares_both_readings() -> None:
    base = portable.transform(signal(1, 44))
    probe = base.copy()
    probe[:100] *= -1
    spectral, coherence = portable.scores(base, base, probe)
    assert spectral < portable.CUT1 and coherence > portable.CUT2
    assert portable.matches(base, base, probe)
    other = base.copy()
    other[284:] += 0.15
    assert not portable.matches(base, other, probe)
    assert not portable.matches(other, base, probe)


def test_rejects_incomplete_corrupted_or_degenerate_input() -> None:
    x = signal(3, 55)
    for bad in (x[:-1], x[:, :3], x * 1e6, x * np.nan, x * 0):
        with pytest.raises(ValueError):
            portable.transform(bad)
    features = portable.epochs(x)
    for bad in (features[:-1], features[:, :-1], features * np.nan):
        with pytest.raises(ValueError):
            portable.summarize(bad)
    valid = portable.summarize(features)
    for bad in (valid[:-1], valid * np.nan, valid * 0):
        with pytest.raises(ValueError):
            portable.matches(valid, valid, bad)
