"""Independent enrollment, recovery, quality and accounting checks."""

import json
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from cryptography.exceptions import InvalidSignature
from noha.crossday import Outcome, Trial, reading
from noha.encoder import WINDOW, normalize
from noha.vault.gate import Credential
from noha.vault.signing import Signature

from data import visits
from ml.eval import crossday as day


def test_masks_both_conditions_before_embedding():
    pair = np.random.default_rng(4).normal(0, 1e-5, (2, 4, 9600))
    encoder = Mock()
    pair[1, 0, : 5 * WINDOW] = 0
    reading(encoder, pair)
    np.testing.assert_array_equal(encoder.embed.call_args.args[0], pair[..., 5 * WINDOW :])
    pair[0, 1, -WINDOW:] = 0
    with pytest.raises(ValueError, match="usable"):
        reading(encoder, pair)
    for bad in (
        pair[0],
        pair[..., 1:],
        np.stack([pair[0], pair[0]]),
        np.full_like(pair, np.nan),
    ):
        with pytest.raises(ValueError):
            reading(encoder, bad)
    encoder.embed.assert_called_once()


def test_calibrate_without_owner_scores_and_reject_test_shape():
    rng = np.random.default_rng(9)
    directions = normalize(rng.normal(size=(12, 2, 24)))
    probes = normalize(directions.mean(axis=1))
    records = [day.Record(s, (p,)) for s, p in zip(directions, probes, strict=True)]
    calibrated = day.calibrate(records)
    assert calibrated["comparisons"] == 132
    assert calibrated["accepted"] <= 1
    assert 0 < calibrated["cutoff"] < 0.99
    with pytest.raises(ValueError):
        day.calibrate(records[:8])
    with pytest.raises(ValueError):
        day.calibrate([day.Record(directions[0], tuple(probes[:3]))])


def test_disjoint_enrollment_and_return(monkeypatch):
    capture = Mock(return_value=None)
    monkeypatch.setattr(day, "capture", capture)
    with pytest.raises(ValueError):
        day.collect(Mock(), day.TRAIN)
    for population, minutes in ((day.CALIBRATION, (1,)), (day.HELD_OUT, (1, 2, 3))):
        capture.reset_mock()
        day.collect(Mock(), population)
        expected = [
            (i, s, m)
            for i in population
            for s, m in [(1, 1), (2, 1), *((3, m) for m in minutes)]
        ]
        assert [call.args[1:] for call in capture.call_args_list] == expected


def test_reopen_same_record_with_each_probe_and_verify_signature(monkeypatch):
    rng = np.random.default_rng(17)
    original = normalize(rng.normal(size=97))
    a, b, c, d = normalize(original + rng.normal(scale=0.003, size=(4, 97)))
    device = bytes(range(32))
    with pytest.raises(ValueError):
        Trial.enroll(np.stack([a, a]), device, 0.5)
    trial = Trial.enroll(np.stack([a, b]), device, 0.5)
    seen = []
    sign = Credential.sign

    def observe(stored, sample, key, digest):
        assert stored == trial.credential and stored is not trial.credential
        seen.append((sample, digest))
        return sign(stored, sample, key, digest)

    monkeypatch.setattr(Credential, "sign", observe)
    for invalid in (-original, 4 * original, original[:-1], np.full_like(a, np.nan)):
        assert trial.check(invalid, device) == Outcome.NO_MATCH
    assert not seen
    assert trial.check(c, bytes(32)) == Outcome.SEALED
    assert trial.check(c, device) == trial.check(d, device) == Outcome.VERIFIED
    assert len({digest for _, digest in seen}) == len(seen) == 3
    assert seen[1][0] is c and seen[2][0] is d
    valid = sign(trial.credential, c, device, bytes(32))
    monkeypatch.setattr(Credential, "sign", Mock(return_value=valid))
    with pytest.raises(InvalidSignature):
        trial.check(c, device)
    monkeypatch.setattr(Credential, "sign", Mock(return_value=Signature(b"other", b"invalid")))
    with pytest.raises(RuntimeError, match="signer"):
        trial.check(c, device)


def test_failed_enrollment_and_missing_probe_are_counted(monkeypatch):
    a, b = np.eye(2)
    enroll = Mock()
    enroll.return_value.check.side_effect = [
        Outcome.VERIFIED,
        Outcome.SEALED,
        Outcome.NO_MATCH,
        Outcome.NO_MATCH,
        Outcome.NO_MATCH,
    ]
    monkeypatch.setattr(Trial, "enroll", enroll)
    records = [day.Record(np.eye(2), (a, None, a)), day.Record(None, (b, b, b))]
    out = day.evaluate(records, 0.6)
    assert out["enrolled"] == out["enrollment_unusable"] == 1
    assert out["different"]["attempts"] == 3
    assert out["genuine"] == {"attempts": 3, "matched": 2, "unusable": 1, "verified": 1}
    assert out["owners_by_verified_count_0_to_3"] == [0, 1, 0, 0]
    assert out["verified_including_enrollment_failures"] == round(1 / 6, 6)
    enroll.assert_called_once()


def test_published_counts():
    result = json.loads(day.OUTPUT.with_name("crossday.json").read_text())
    for name in ("four_positions", "lab_cap_61"):
        assert len(result[name]["runs"]) == 3
        for row in result[name]["runs"]:
            n = row["enrolled"]
            assert n + row["enrollment_unusable"] + row["enrollment_gate_failures"] == 16
            histogram = row["owners_by_verified_count_0_to_3"]
            assert sum(histogram) == n
            assert sum(i * h for i, h in enumerate(histogram)) == row["genuine"]["verified"]
            for suffix, mult in (("genuine", 1), ("different", 15)):
                for prefix, minutes in (("", 3), ("minutes_2_3_", 2)):
                    counts = row[prefix + suffix]
                    assert counts["attempts"] == minutes * n * mult
                    assert (
                        0
                        <= counts["verified"]
                        <= counts["matched"]
                        <= counts["attempts"] - counts["unusable"]
                    )


@pytest.mark.slow
def test_local_recordings_reproduce_matching(monkeypatch):
    for manifest in (visits.MANIFEST, visits.CLOSED_MANIFEST, visits.REPEATS):
        if any(
            not (visits.CACHE / Path(line.split()[1]).name).is_file()
            for line in manifest.read_text().splitlines()
        ):
            pytest.skip("Optional OpenNeuro cache unavailable")
    monkeypatch.setattr(visits, "fetch", lambda *a, **kw: pytest.fail("network requested"))
    report = day.report()["four_positions"]
    previous = json.loads(day.OUTPUT.with_name("crossday.json").read_text())["four_positions"]
    assert report["calibration"] == pytest.approx(previous["calibration"])
    run = report["runs"][0]
    assert run["enrolled"] == previous["runs"][0]["enrolled"]
    for group in ("genuine", "different"):
        assert run[group]["matched"] == previous["runs"][0][group]["matched"]
    assert run["genuine"]["verified"] > 0
