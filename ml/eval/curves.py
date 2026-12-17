"""Aggregate same-visit PhysioNet score curves. No embeddings, IDs or scores on disk."""

import argparse
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np
from noha.encoder import DURATIONS, Encoder

from ml.eval import baseline, metric
from ml.train.metric import CALIBRATION, HELD_OUT

OUTPUT = Path(__file__).parents[1] / "metrics" / "curves.json"
NORMAL = NormalDist()
EDGE = 0.0001
EXTENT = NORMAL.inv_cdf(1 - EDGE)


def det_axis(rate: float) -> float:
    """Normal probability axis. Clamp only the plotted tails, never the reported rates."""
    z = NORMAL.inv_cdf(min(1 - EDGE, max(EDGE, rate)))
    return round((1 + z / EXTENT) / 2, 7)


def summarize(
    disjoint: baseline.Trials, rolling: baseline.Trials, cutoff: float
) -> dict[str, object]:
    """Report empirical ROC/DET vertices, frozen errors and time-bin counts."""
    pos = np.sort(disjoint.genuine.ravel())
    neg = np.sort(disjoint.impostor.ravel())
    if (
        not pos.size
        or not neg.size
        or not np.isfinite(
            np.r_[pos, neg, rolling.genuine.ravel(), rolling.impostor.ravel(), cutoff]
        ).all()
    ):
        raise ValueError("Expected finite verification scores and a frozen threshold")

    def point(fa: int, fr: int) -> list[float]:
        return [fa, fr, det_axis(fa / neg.size), det_axis(fr / pos.size)]

    # Sweep tied observations together. Remove only interior points on straight runs.
    cuts = np.unique(np.r_[pos, neg, np.inf])[::-1]
    fa = neg.size - np.searchsorted(neg, cuts)
    fr = np.searchsorted(pos, cuts)
    keep = np.ones(cuts.size, dtype=bool)
    for axis in (fa, fr):
        keep[1:-1] &= (axis[:-2] != axis[1:-1]) | (axis[1:-1] != axis[2:])
    vertices = [point(int(a), int(r)) for a, r in zip(fa[keep], fr[keep], strict=True)]
    fixed = point(int((neg >= cutoff).sum()), int((pos < cutoff).sum()))
    # For each person the impostor axis is ordered by template, then probe time.
    times = rolling.genuine.shape[1]
    negatives = rolling.impostor.reshape(-1, times)
    timeline = np.column_stack(
        (
            (negatives >= cutoff).sum(axis=0),
            (rolling.genuine < cutoff).sum(axis=0),
        )
    )
    return {
        "genuine": pos.size,
        "impostor": neg.size,
        "eer": round(disjoint.equal_error_rate(), 6),
        "fixed": fixed,
        "vertices": vertices,
        "timeline": timeline.tolist(),
    }


def report() -> dict[str, object]:
    """Regenerate the original held-out comparisons and check the published rates."""
    archived = json.loads(metric.OUTPUT.read_text())["measurements"]
    output: dict[int, dict[str, object]] = {duration: {} for duration in DURATIONS}
    for name, data, seconds, cutoff in metric.frozen_cohorts(
        Encoder.load(), CALIBRATION, HELD_OUT
    ):
        pool = seconds // baseline.WINDOW_SECONDS
        trials = baseline.trials(data, pool)
        rolling = baseline.trials(data, pool, rolling=True)
        row = summarize(trials, rolling, cutoff)
        key = f"{name}_{seconds}s_"
        for field, measured in {
            "genuine_trials": trials.genuine.size,
            "impostor_trials": trials.impostor.size,
            "eer": row["eer"],
            "far": round(float((trials.impostor >= cutoff).mean()), 6),
            "frr": round(float((trials.genuine < cutoff).mean()), 6),
        }.items():
            if measured != archived[key + field]:
                raise ValueError(f"Published metric differs for {key}{field}")
        row["frrInterval"] = [archived[key + label] for label in ("frr_low", "frr_high")]
        output[seconds][name] = row
    return {
        "subjects": len(HELD_OUT),
        "calibration": len(CALIBRATION),
        "target": baseline.FAR_TARGET,
        "stride": baseline.WINDOW_SECONDS,
        "detTicks": [[p, det_axis(p / 100)] for p in (0.1, 1, 10, 50, 90, 99, 99.9)],
        "series": [{"seconds": seconds, **models} for seconds, models in output.items()],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    serialized = json.dumps(report(), allow_nan=False, separators=(",", ":")) + "\n"
    if opts.check:
        if OUTPUT.read_text() != serialized:
            raise SystemExit("Frozen score report differs from the archive")
        print("Reproduced all held-out counts, curves and rolling scores")
    else:
        OUTPUT.write_text(serialized)
        print(f"Saved aggregate PhysioNet curves to {OUTPUT.name}")
