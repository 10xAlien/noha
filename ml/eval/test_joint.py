"""The joint vector represents fixed weighted similarities, with train-only fitting."""

import numpy as np
import pytest
from noha.encoder import WINDOW, normalize
from noha.joint import DIMENSIONS
from noha.longitudinal import SPATIAL, features

from ml.eval import joint as evaluation
from ml.train import joint


def _synthetic():
    rng = np.random.default_rng(5)
    return rng.normal(size=(32, 2, 15, 97)), rng.normal(size=(32, 2, 15, 97))


def test_cosine_is_weighted_sum_of_separate_scores() -> None:
    model = joint.fit(*_synthetic())
    rng = np.random.default_rng(6)
    raw = rng.normal(0, 1e-5, (2, 2, 4, 5 * WINDOW))
    opened = np.stack([features(s[0], "open") for s in raw])
    closed = np.stack([features(s[1], "closed") for s in raw])
    vectors = np.stack([model.embed(session) for session in raw])
    assert vectors.shape == (2, DIMENSIONS) == (2, 291)
    np.testing.assert_allclose(vectors, model.pool(opened, closed))
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1)
    expected = 0.0
    for view, values, weight in (
        (model.paired, 0.4 * opened + 0.6 * closed, 0.5),
        (model.opened, opened, 0.2),
        (model.closed, closed, 0.3),
    ):
        a = normalize(view.spatial.project(values[..., :SPATIAL]).mean(axis=1))
        b = normalize(view.temporal.project(values[..., SPATIAL:]).mean(axis=1))
        expected += weight * (0.75 * (a[0] @ a[1]) + 0.25 * (b[0] @ b[1]))
    np.testing.assert_allclose(vectors[0] @ vectors[1], expected)


def test_refuse_bad_pairs_and_training_features() -> None:
    x, y = _synthetic()
    with pytest.raises(ValueError, match="finite paired"):
        joint.fit(x, y[:-1])
    with pytest.raises(ValueError, match="finite paired"):
        joint.fit(x, y * np.nan)
    model = joint.fit(x, y)
    with pytest.raises(ValueError, match="matching"):
        model.pool(x, y[:-1])
    with pytest.raises(ValueError, match="paired"):
        model.embed(np.ones((4, 9600)))
    for n in (0, WINDOW - 1, WINDOW + 1):
        with pytest.raises(ValueError, match="complete"):
            model.embed(np.ones((2, 4, n)))
    with pytest.raises(ValueError, match="Flat"):
        model.embed(np.ones((2, 4, WINDOW)))


def test_train_requests_only_development_pairs(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = []

    def pairs(subjects, mode):
        requests.append((subjects, mode))
        return np.random.default_rng(9).normal(0, 1e-5, (3, 2, 2, 4, 9600))

    monkeypatch.setattr(joint, "recordings", pairs)
    model = joint.train()
    assert requests == [(range(1, 33), "both")]
    assert not hasattr(model, "threshold")
    monkeypatch.setattr(joint, "TRAIN", range(1, 34))
    with pytest.raises(ValueError, match="01–32"):
        joint.train()
    assert len(requests) == 1


def test_partition_reproduction_and_no_omitted_or_repeated_participants() -> None:
    partitions = list(evaluation.partitions())
    assert len(partitions) == 8
    np.testing.assert_array_equal(partitions[0].ravel(), np.arange(32))
    rng = np.random.default_rng(1349)
    for split in partitions[1:]:
        np.testing.assert_array_equal(split.ravel(), rng.permutation(32))
    x, y = _synthetic()
    result = evaluation.compare(x, y, partitions[0])
    assert all(0 <= row["far"] <= 0.01 for row in result.values())
    duplicate = partitions[0].copy()
    duplicate[0, 0] = duplicate[1, 0]
    with pytest.raises(ValueError, match="disjoint"):
        evaluation.compare(x, y, duplicate)
