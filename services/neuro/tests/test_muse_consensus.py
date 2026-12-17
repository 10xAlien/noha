"""Synthetic invariants for the public Muse transform. The cohort study uses real EEG."""

from dataclasses import replace

import numpy as np
import pytest
from noha import muse, muse_consensus


def signal(seed: int):
    rng = np.random.default_rng(seed)
    noise = rng.normal(size=(24, 4, 1024))
    mixing = rng.normal(size=(4, 4))
    return (mixing @ noise + noise) * 5e-6


@pytest.fixture(scope="module")
def development():
    return [(signal(i), signal(i) + 0.05 * signal(i + 8)) for i in range(4)]


@pytest.fixture(scope="module")
def fitted(development):
    return muse_consensus.ConsensusMuse.fit(development)


def test_response_is_continuous_and_independent_of_cohort_order(fitted, development):
    other = muse_consensus.ConsensusMuse.fit(development[::-1])
    x, y = development[0]
    a, b = fitted.enroll((x, y))
    assert len(a) == muse.WIDTH
    assert not np.allclose(a, b)
    np.testing.assert_allclose(np.linalg.norm([a, b], axis=1), 1)
    np.testing.assert_allclose(fitted.probe(x), a, atol=1e-10)
    np.testing.assert_allclose(other.probe(x), a, atol=1e-10)
    np.testing.assert_allclose(other.enroll((y, x)), [b, a], atol=1e-10)
    assert muse_consensus.CUTOFF > muse.CUTOFF


def test_spectral_checks_require_independent_support(fitted, development):
    original = development[1][0]
    fitted.probe(original)
    with pytest.raises(ValueError, match="Inconsistent Muse signal"):
        replace(fitted, late=-fitted.late).probe(original)
    smooth = replace(fitted.smooth, early=-fitted.smooth.early)
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        replace(fitted, smooth=smooth).probe(original)
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        replace(fitted, analysis=-fitted.analysis).probe(original)


def test_insufficient_data_and_foreign_signals_fail_closed(fitted, development):
    with pytest.raises(ValueError, match="Insufficient development pairs"):
        muse_consensus.ConsensusMuse.fit(development[:2])
    with pytest.raises(ValueError, match="Insufficient development EEG"):
        muse_consensus.ConsensusMuse.fit([(signal(0)[:-1], signal(1))] * 3)
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        fitted.probe(signal(50))
    for bad in (signal(1)[:11], signal(1) * 0, signal(1) * np.nan, signal(1) * 1e6):
        with pytest.raises(ValueError, match="Insufficient clean Muse EEG"):
            fitted.probe(bad)
