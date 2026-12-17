"""Counts and curve geometry are reproducible without publishing individual scores."""

import json

import numpy as np
import pytest

from data.eegmmidb import CACHE
from ml.eval import baseline, curves, metric


def test_tied_scores_move_together_and_cutoff_is_inclusive():
    scores = baseline.Trials(np.array([[1.0, 0.5]]), np.array([[0.5, 0.0]]))
    result = curves.summarize(scores, scores, 0.5)
    assert [p[:2] for p in result["vertices"]] == [[0, 2], [0, 1], [1, 0], [2, 0]]
    assert result["fixed"][:2] == [1, 0]
    assert result["timeline"] == [[1, 0], [0, 0]]
    assert result["eer"] == 0.25
    with pytest.raises(ValueError, match="finite"):
        curves.summarize(scores, scores, np.nan)


def test_rolling_group_order_and_equal_disjoint_endpoints():
    cohort = np.random.default_rng(11).normal(size=(5, 2, 15, 6))
    for pool in [1, 3, 5, 15]:
        fixed = baseline.trials(cohort, pool)
        rolled = baseline.trials(cohort, pool, rolling=True)
        np.testing.assert_allclose(fixed.genuine, rolled.genuine[:, ::pool])
        np.testing.assert_allclose(
            fixed.impostor.reshape(5, 4, -1),
            rolled.impostor.reshape(5, 4, -1)[:, :, ::pool],
        )


def test_report_tracks_reference_and_metric_at_all_durations():
    archive = json.loads(metric.OUTPUT.read_text())["measurements"]
    result = json.loads(curves.OUTPUT.read_text())
    assert sorted(result) == [
        "calibration",
        "detTicks",
        "series",
        "stride",
        "subjects",
        "target",
    ]
    assert [r["seconds"] for r in result["series"]] == [4, 12, 20, 60]
    assert result["stride"] == 4 and result["subjects"] == 16
    for row in result["series"]:
        for name in ["metric", "reference"]:
            data = row[name]
            assert sorted(data) == [
                "eer",
                "fixed",
                "frrInterval",
                "genuine",
                "impostor",
                "timeline",
                "vertices",
            ]
            key = f"{name}_{row['seconds']}s_"
            assert data["genuine"] == archive[key + "genuine_trials"]
            assert data["impostor"] == archive[key + "impostor_trials"]
            assert round(data["fixed"][0] / data["impostor"], 6) == archive[key + "far"]
            assert round(data["fixed"][1] / data["genuine"], 6) == archive[key + "frr"]
            assert data["eer"] == archive[key + "eer"]
            assert data["frrInterval"] == [archive[key + "frr_low"], archive[key + "frr_high"]]
            points = np.asarray(data["vertices"])
            assert points[0].tolist() == [0, data["genuine"], 0, 1]
            assert points[-1].tolist() == [data["impostor"], 0, 1, 0]
            assert (np.diff(points, axis=0) * [1, -1, 1, -1] >= 0).all()
            timeline = np.asarray(data["timeline"])
            assert timeline.shape == ((60 - row["seconds"]) // 4 + 1, 2)
            assert (timeline >= 0).all() and (timeline <= [240, 16]).all()
            every = row["seconds"] // 4
            assert timeline[::every].sum(axis=0).tolist() == data["fixed"][:2]


@pytest.mark.slow
def test_exact_aggregate_reproduction():
    if not all(
        (CACHE / f"S{subject:03}R{run:02}.edf").is_file()
        for subject in (*curves.CALIBRATION, *curves.HELD_OUT)
        for run in (1, 2)
    ):
        pytest.skip("Run the public metric evaluation to populate the PhysioNet cache")
    assert curves.report() == json.loads(curves.OUTPUT.read_text())
