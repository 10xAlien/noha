"""All recordings are generated in memory or in a temporary test directory."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from types import SimpleNamespace

import numpy as np
import pytest

from ml.eval import wearable_dates as study

START = datetime(2025, 1, 2, 9)
WEEK = timedelta(days=7)


def records():
    return [
        study.Recording(f"wearer-{person}", START + WEEK * visit, f"file-{person}-{visit}.npy")
        for person in range(3)
        for visit in (1, 0)
    ]


def signal(seed, seconds=8, rate=256):
    return np.random.default_rng(seed).normal(0, 12e-6, size=(4, seconds * rate))


def test_dates_sorted_before_capture_and_no_ambiguous_identifiers():
    rows = records()
    assert study._cohort(rows)[0] == [[rows[1]], [rows[0]]]
    for changes, error in (
        ({"source": rows[1].source}, "Repeated"),
        ({"person": rows[1].person.upper()}, "Ambiguous"),
        ({"start": START + timedelta(hours=1)}, "distinct dates"),
        ({"start": START.replace(tzinfo=UTC)}, "time zone"),
        ({"rate": 10}, "sample rate"),
    ):
        with pytest.raises(ValueError, match=error):
            study._cohort([replace(rows[0], **changes), *rows[1:]])
    with pytest.raises(ValueError, match="one or two"):
        study._cohort([*rows, replace(rows[0], source="x"), replace(rows[0], source="y")])


def test_no_overlap_or_midnight_crossover():
    first = records()[0]
    second = replace(first, source="later", start=first.start + timedelta(seconds=7))
    with pytest.raises(ValueError, match="Overlapping"):
        study._capture([first, second], lambda _: signal(1), set())
    late = replace(first, start=START.replace(hour=23, minute=59, second=55))
    with pytest.raises(ValueError, match="calendar day"):
        study._capture([late], lambda _: signal(1), set())


def test_disjoint_resampling_and_quality_rejections():
    row = replace(records()[0], rate=128)
    x = signal(3, 16, row.rate)
    a, b = study._capture([row], lambda _: x, set())
    assert a.shape == b.shape == (2, 4, 1024)
    x[0, : 8 * row.rate] = 0
    first, second = study._capture([row], lambda _: x, set())
    assert len(first) == 0
    np.testing.assert_array_equal(second, b)


def test_relabeling_source_or_reusing_even_one_clean_epoch_fails():
    x, y = signal(1), signal(2)
    seen = set()
    study._capture([records()[0]], lambda _: x, seen)
    with pytest.raises(ValueError, match="Duplicate source signal"):
        study._capture([records()[2]], lambda _: x.astype(np.float32), seen)
    y[:, 1024:] = x[:, :1024]
    with pytest.raises(ValueError, match="Repeated clean epoch"):
        study._capture([records()[2]], lambda _: y, seen)
    with pytest.raises(ValueError, match="four channels"):
        study._capture([records()[0]], lambda _: x[:3], set())


def test_enrollment_finishes_before_any_return_load_and_refusals_count(monkeypatch):
    rows = records()
    rows.extend(study.Recording("fourth", START + WEEK * i, f"fourth-{i}") for i in range(3))
    issued = []

    def load(row):
        if row.start != START:
            assert len(issued) == 3 * study.RUNS
        return signal(rows.index(row), 4 if row.person == "fourth" else 8)

    def fit(pairs):
        assert len(pairs) == 3
        return SimpleNamespace(enroll=lambda _: 10, probe=lambda _: None)

    def issue(value, cutoff):
        issued.append(value)
        return SimpleNamespace(restore=lambda: object())

    profile = SimpleNamespace(
        OneDayMuse=SimpleNamespace(fit=fit),
        MIN_CLEAN=1,
        CUTOFF=1.9,
        __name__="test",
        __file__=__file__,
    )
    monkeypatch.setattr(study, "issue", issue)
    result = study.evaluate(rows, load, profile)
    assert result["people"] == 4 and result["enrolled"] == 3
    assert result["return_days"] == 5 and result["people_with_multiple_returns"] == 1
    assert result["same_returns_every_run"]["people_every_available_day"] == 0
    for run in result["runs"]:
        for slot in run["readings"].values():
            assert slot["owner_attempts"] == slot["owner_rejected_before_gate"] == 3
            assert slot["other_attempts"] == slot["other_rejected_before_gate"] == 12
    assert not study.wrong_person_signed(result)


def test_wrong_signature_even_after_missing_unlock_fails_whole_run(monkeypatch):
    def row(owner):
        return SimpleNamespace(
            restore=lambda: row(owner + 10), reopen=lambda: owner, device=b""
        )

    monkeypatch.setattr(study, "recover_probe", lambda owner, _, sample: owner == sample)
    probes = {(0, 1): [0, 10], (0, 2): [0, 10], (1, 1): [None, 10], (2, 1): [2, 12]}
    readings, passed = study._verify({i: row(i) for i in range(3)}, probes)
    assert readings["B"]["other_verified"] == 1
    assert study.wrong_person_signed({"runs": [{"readings": readings}]})
    assert study._totals(passed, set(probes)) == {
        "both_on_return_days": 3,
        "people_at_least_once": 2,
        "people_every_available_day": 2,
        "people_both_days": 1,
    }


def test_manifest_and_real_vault_signatures_on_synthetic_eeg(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "RUNS", 1)
    lines = ["person,start,source,rate,sha256"]
    # The same synthetic waveform family receives fresh noise on the second date.
    for seed, row in enumerate(records()):
        person = seed // 2
        t = np.arange(192 * 256) / 256
        bands = 2 * np.arange(4)[:, None] + 7 + person * 5
        x = signal(seed, 192) + 16e-6 * np.sin(2 * np.pi * bands * t)
        path = tmp_path / row.source
        np.save(path, x)
        digest = sha256(path.read_bytes()).hexdigest()
        lines.append(f"{row.person},{row.start.isoformat()},{row.source},256,{digest}")
    manifest = tmp_path / "private.csv"
    manifest.write_text("\n".join(lines))
    result = study.from_manifest(manifest)
    assert result["enrolled"] == result["return_days"] == 3
    assert not study.wrong_person_signed(result)
    assert all(x["other_attempts"] == 6 for x in result["runs"][0]["readings"].values())
    assert not any(s in json.dumps(result) for s in ("wearer-", ".npy", "2025-", digest))
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        study.from_manifest(manifest)
    manifest.write_text("\n".join(lines).replace("file-0", "../file-0"))
    with pytest.raises(ValueError, match="recording name"):
        study.from_manifest(manifest)


def test_real_signatures_after_restore_and_other_person_controls():
    # Exercise actual verification independently of the signal screen. These
    # orthogonal synthetic vectors check signer recovery, not EEG accuracy.
    basis, _ = np.linalg.qr(np.random.default_rng(29).normal(size=(64, 2)))
    vectors = basis.T
    gallery = {
        i: study.issue(np.stack([x, x]), study.muse_v4_1.CUTOFF) for i, x in enumerate(vectors)
    }
    probes = {(i, 1): [x, x] for i, x in enumerate(vectors)}
    readings, passed = study._verify(gallery, probes)
    assert passed == set(probes)
    for slot in readings.values():
        assert slot["owner_verified"] == 2
        assert slot["other_attempts"] == 2
        assert slot["other_verified"] == 0
