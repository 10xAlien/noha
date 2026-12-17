"""Check the published cross-day results against the active sources and all five runs."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
from noha import muse_v4_2

from data import muse, universe
from ml.eval import muse_independent, muse_transfer, wearable_dates
from ml.eval import muse_v4_2 as study
from ml.eval.muse_v4 import wrong_person_signed

METRICS = study.OUTPUT.parent


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("count", [4, 5, 51])
def test_alternation_preserves_whole_disjoint_epochs_and_discards_only_tail(count):
    raw = np.arange(4 * (count * muse.SAMPLES + 10), dtype=np.float64).reshape(4, -1)
    epochs = raw[:, :-10].reshape(4, count, -1)
    split = muse_transfer.alternate(raw).reshape(4, count, -1)
    np.testing.assert_array_equal(split[:, : count // 2], epochs[:, 1::2])
    np.testing.assert_array_equal(split[:, count // 2 :], epochs[:, ::2])


@pytest.mark.parametrize(
    "suffix, enrolled", [("", 10), ("-extended", 20), ("-interleaved", 20)]
)
def test_wearable_reports_bind_the_signer_and_keep_all_22_people(suffix, enrolled):
    path = METRICS / f"muse-v4.2-universe{suffix}.json"
    report = json.loads(path.read_text())
    protocol = report["protocol"]
    assert protocol["model_sha256"] == digest(Path(muse_v4_2.__file__))
    assert protocol["evaluator_sha256"] == digest(Path(wearable_dates.__file__))
    assert protocol["sealed_cutoff"] == muse_v4_2.CUTOFF
    acq = report["acquisition"]
    assert acq["manifest_sha256"] == digest(universe.MANIFEST)
    assert acq["reader_sha256"] == digest(Path(universe.__file__))
    if suffix == "-interleaved":
        assert acq["split_sha256"] == digest(Path(muse_transfer.__file__))
    else:
        gaps = {int(k): v for k, v in acq["calendar_day_gaps"].items()}
        assert (min(gaps), max(gaps), sum(gaps.values())) == (3, 16, 22)
    assert report["people"] == report["return_days"] == 22
    assert report["enrolled"] == enrolled
    assert len(report["runs"]) == 5
    assert not wearable_dates.wrong_person_signed(report)
    for run in report["runs"]:
        assert set(run["readings"]) == {"A", "B"}
        for slot in run["readings"].values():
            assert slot["owner_attempts"] == enrolled
            assert slot["other_attempts"] == 21 * enrolled
            assert slot["other_rejected_before_gate"] < slot["other_attempts"]
            assert slot["owner_verified"] >= run["both_on_return_days"]
        assert (
            run["both_on_return_days"]
            >= report["same_returns_every_run"]["both_on_return_days"]
        )


def test_signed_reports_match_current_protocol_and_have_no_wrong_signatures():
    report = json.loads((METRICS / "muse-v4.2.json").read_text())
    assert report["protocol"] == study.protocol()
    assert not wrong_person_signed(report)
    assert len(report["runs"]) == 5
    for run in report["runs"]:
        slots = [slot for v in run["visits"].values() for slot in v["readings"].values()]
        assert sum(slot["owner_attempts"] for slot in slots) == 40
        assert sum(slot["other_attempts"] for slot in slots) == 440
    independent = json.loads((METRICS / "muse-v4.2-independent.json").read_text())
    assert independent["protocol"] == muse_independent.protocol(muse_v4_2)
    assert not muse_independent.wrong_person_signed(independent)


@pytest.mark.parametrize("split, windows", [("development", 17841), ("confirmation", 15721)])
def test_rolling_screen_retains_all_windows(split, windows):
    report = json.loads((METRICS / f"muse-v4.2-stress-{split}.json").read_text())
    assert report["manifest_sha256"] == digest(study.MANIFEST)
    assert report["evaluator_sha256"] == digest(Path(study.__file__))
    assert report["split"] == split
    for group in ("enrolled", "omitted"):
        assert report["groups"][group]["windows"] == windows
    for totals in report["groups"].values():
        assert totals["challenges"] == 5 * totals["flagged_pairs"]
        assert totals["other_signatures"] == [0] * 5
