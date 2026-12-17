"""Muse S calibration and return checks using only independently generated voltages."""

import numpy as np
import pytest
from noha import muse_v6 as muse
from noha.encoder import Matrix

from data import heroic
from data import muse as source

type Pairs = list[tuple[Matrix, Matrix]]


def signal(person: int, seed: int, count: int = muse.MIN_CLEAN) -> Matrix:
    """A fixed spatial mixture and four tones, with fresh phases and noise per visit."""
    rng = np.random.default_rng(seed)
    mix = np.eye(4) + 0.3 * np.random.default_rng(17 + person).normal(size=(4, 4))
    time = np.arange(source.SAMPLES) / source.HZ
    frequencies = np.array([7, 11, 17, 23]) + person
    phase = rng.uniform(-np.pi, np.pi, (count, 4, 1))
    tones = np.sin(2 * np.pi * frequencies[None, :, None] * time + phase)
    noise = 0.25 * rng.normal(size=tones.shape)
    return (mix @ (tones + noise)) * 1e-5


@pytest.fixture(scope="module")
def pairs() -> Pairs:
    return [(signal(i, 100 + i), signal(i, 200 + i)) for i in range(4)]


@pytest.fixture(scope="module")
def model(pairs: Pairs) -> muse.OneDayMuse:
    return muse.OneDayMuse.fit(pairs)


def test_descriptors_preserve_window_boundaries() -> None:
    raw = signal(0, 500, muse.MIN_CLEAN + 4)
    features = muse.epochs(raw)
    assert features.shape == (len(raw), 38, 56)
    for start in (0, 4):
        block = slice(start, start + muse.MIN_CLEAN)
        row = muse.summarize(features[block])
        assert row.contact.shape == (368,)
        assert row.spectrum.shape == (1996,)
        reference = muse.describe(raw[block])
        np.testing.assert_allclose(row.contact, reference.contact, atol=1e-11)
        np.testing.assert_allclose(row.spectrum, reference.spectrum, atol=1e-11)
    with pytest.raises(ValueError, match="Insufficient clean"):
        muse.summarize(features[: muse.MIN_CLEAN - 1])


def test_new_probes_recognize_distinct_wearers_and_retain_fresh_variation(
    pairs: Pairs, model: muse.OneDayMuse
) -> None:
    enrolled = np.stack([model.enroll(pair) for pair in pairs])
    assert enrolled.shape == (4, 2, 368)
    np.testing.assert_allclose(np.linalg.norm(enrolled, axis=-1), 1)
    for person in range(4):
        volts = signal(person, 300 + person)
        probe = model.probe(volts)
        np.testing.assert_allclose(model.encode(muse.describe(volts), individual=True), probe)
        assert probe.shape == (368,)
        assert np.linalg.norm(probe) == pytest.approx(1)
        similarities = enrolled @ probe
        assert similarities[person].min() > 0.95
        assert np.delete(similarities, person, axis=0).max() < 0.5

    first, second = model.probe(signal(0, 300)), model.probe(signal(0, 400))
    assert 0.95 < first @ second < 1 - 1e-6


def test_reordering_the_calibration_rows_preserves_the_embedding(
    pairs: Pairs, model: muse.OneDayMuse
) -> None:
    rows = [(muse.describe(a), muse.describe(b)) for a, b in pairs]
    permuted = muse.OneDayMuse.calibrate([rows[i] for i in (2, 0, 3, 1)])
    probe = signal(2, 302)
    np.testing.assert_allclose(permuted.probe(probe), model.probe(probe), atol=1e-10)
    np.testing.assert_allclose(permuted.enroll(pairs[2]), model.enroll(pairs[2]), atol=1e-10)
    with pytest.raises(ValueError, match="calibration group"):
        muse.OneDayMuse.calibrate(rows[:2])


def test_unknown_wearer_disagreement_and_duplicate_leaders_are_rejected(
    pairs: Pairs, model: muse.OneDayMuse
) -> None:
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        model.probe(signal(4, 304))
    contact = muse.describe(signal(0, 300)).contact
    spectrum = muse.describe(signal(1, 301)).spectrum
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        model.encode(muse.Reading(contact, spectrum))
    duplicate = muse.OneDayMuse.fit([pairs[0], pairs[0], pairs[1]])
    with pytest.raises(ValueError, match="Outside Muse signal support"):
        duplicate.probe(pairs[0][0])


def test_bad_signal_fails_before_calibration_enrollment_or_probe(
    pairs: Pairs, model: muse.OneDayMuse
) -> None:
    a, b = pairs[0]
    for bad in (a[:-1], np.zeros_like(a), a * 1e6, a * np.nan, np.full_like(a, np.inf)):
        with pytest.raises(ValueError, match="Insufficient clean"):
            model.probe(bad)
        with pytest.raises(ValueError, match="Insufficient clean"):
            model.enroll((bad, b))
        with pytest.raises(ValueError, match="Insufficient clean"):
            muse.OneDayMuse.fit([(bad, b), *pairs[1:]])
    duplicated = a.copy()
    duplicated[:, 1] = duplicated[:, 0]
    assert source.quality(duplicated).all()
    with pytest.raises(ValueError, match="Inconsistent Muse signal"):
        model.probe(duplicated)


def test_additional_spectral_veto_preserves_strong_projections(pairs):
    from noha import muse_v6_guard as guard

    assert not guard.supported(np.array([0.26, 0.32, -0.13]))
    assert not guard.supported(np.array([0.26, np.nan, -0.13]))
    assert guard.supported(np.array([0.27, 0.41, -0.13]))
    assert guard.supported(np.array([0.04, 0.31, -0.13]))
    model = guard.OneDayMuse.fit(pairs)
    assert isinstance(model, guard.OneDayMuse)
    row = muse.describe(pairs[0][1])
    np.testing.assert_allclose(model.encode(row), muse.OneDayMuse.encode(model, row))


def test_both_reference_panels_must_agree_on_the_same_evidence():
    from dataclasses import replace

    from ml.eval.muse_v6_personal import Evidence, passes

    phase = Evidence(1.2, 0.10, 0.22, 0.06, 1.05, 0.80, 0.92)
    shape = Evidence(1.18, 0.10, 0.32, 0.17, 1.00, 0.36, 0.80)
    assert passes(phase, phase) and passes(shape, shape)
    assert not passes(phase, shape)
    assert not passes(phase, replace(phase, lag=0.65))
    assert not passes(shape, replace(shape, spectral_lead=0.10))
    assert not passes(phase, replace(phase, spectral=float("nan")))


def test_field_replay_evidence_matches_pinned_implementation(monkeypatch, tmp_path):
    """Reject stale results, mixed protocols and examples that missed a credential set."""
    import json
    from hashlib import sha256

    from noha import muse_field

    from ml.eval.muse import ROOT, RUNS
    from ml.eval.muse_v6 import protocol

    def result(name):
        return json.loads((ROOT / "ml/metrics" / f"muse-v6{name}.json").read_bytes())

    # Isolate the HEROIC roster while verifying the full chain of pinned protocols.
    monkeypatch.setattr(heroic, "CACHE", tmp_path)
    (tmp_path / heroic.FILENAME).touch()
    monkeypatch.setattr(heroic, "participants", lambda: tuple(range(1, 13)))
    muse_field._check_profile()
    original = result("")
    guarded = result("-guard")
    personal = result("-personal")
    assert original["protocol"] == protocol()
    for path, digest in guarded["sha256"].items():
        assert sha256((ROOT / path).read_bytes()).hexdigest() == digest
    assert personal["sha256"] == guarded["sha256"]["ml/eval/muse_v6_personal.py"]
    assert original["evaluator_sha256"] == guarded["sha256"]["ml/eval/muse_v6.py"]
    assert muse_field.DEFAULT in guarded["field"]["verified_pairs_every_run"]
    for key in ("lab", "field"):
        study = guarded[key]
        assert len(study["runs"]) == RUNS
        assert study["omitted_screen"]["matches"] == 0
        assert all(not src["guarded"] for src in study["external_screen"].values())
        assert study["verified_pairs_every_run"] == original[key]["verified_pairs_every_run"]
        assert len(study["verified_pairs_every_run"]) == len(
            set(study["verified_pairs_every_run"])
        )
        for run in study["runs"]:
            assert run["both"] == len(study["verified_pairs_every_run"])
            for counts in run["readings"].values():
                assert counts["other_verified"] == 0
                assert (
                    counts["other_at_gate"]
                    <= counts["other_usable"]
                    <= counts["other_attempts"]
                )
                assert (
                    counts["owner_attempts"] + counts["other_attempts"]
                    == study["people"] * study["enrolled"]
                )
        assert personal[key]["wrong_matches"] == 0
        assert all(not run["other_verified"] for run in personal[key]["runs"])
