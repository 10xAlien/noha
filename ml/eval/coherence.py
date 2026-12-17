"""Participant-disjoint development folds, independent calibration and sealed validation."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from noha.coherence import CoherenceEncoder
from noha.crossday import FourChannelEncoder
from noha.encoder import Matrix, normalize
from noha.mixed import CUTOFF as MIXED_CUTOFF
from noha.recordings import load_joint, load_mixed
from noha.vault import drift
from noha.vault.projection import WORD

from ml.eval import baseline, crossday, joint, sealed
from ml.eval.visits import CALIBRATION, HELD_OUT, TRAIN
from ml.train import coherence, longitudinal, phase

OUTPUT = Path(__file__).parents[1] / "metrics" / "mixed.local.json"
CALIBRATION_MINUTES = (1, 2)
TARGET = 0.005
CUTOFF = 1.019254487257442
CUTOFFS = {
    "mixed": MIXED_CUTOFF,
    "coherence": CUTOFF,
    "joint-strict": 1.1462798818342792,
    "coherence-standard": 1.0153436388335664,
    "fusion": 0.937168425567266,
}
STRICT = {"joint-strict", "coherence"}


def combine(hann: Matrix, tapers: Matrix, *, mixed: bool) -> Matrix:
    """Independent score-fusion implementation used for development and the first fusion."""
    # Joint base, multitaper shape, real coherency, lag, Hann shape and imaginary coherency.
    blocks = (
        tapers[..., :291],
        tapers[..., 291:531],
        tapers[..., 531:675],
        tapers[..., 675:],
        hann[..., 291:771],
        hann[..., 771:],
    )
    weights = (5, 0, 2, 1, 1, 1) if mixed else (3, 2, 1, 2, 1, 1)
    return np.concatenate(
        [np.sqrt(w / 10) * normalize(x) for w, x in zip(weights, blocks, strict=True) if w],
        axis=-1,
    )


@dataclass(frozen=True, repr=False)
class Fusion:
    hann: phase.PhaseEncoder
    multitaper: CoherenceEncoder

    def embed(self, paired: Matrix) -> Matrix:
        return combine(self.hann.embed(paired), self.multitaper.embed(paired), mixed=False)


def encoder(variant: str) -> FourChannelEncoder:
    if variant == "mixed":
        return load_mixed()
    if variant == "joint-strict":
        return load_joint()
    if variant == "fusion":
        return Fusion(phase.train(), coherence.train())
    if variant in ("coherence", "coherence-standard"):
        return coherence.train()
    raise ValueError("No such evaluation model")


def development() -> dict[str, object]:
    """Reproduce the joint development ROC protocol without quality or key recovery."""
    cohort = coherence.development()
    hann = phase.extract(longitudinal.recordings(TRAIN, "both"))
    scores: list[dict[str, dict[str, float]]] = []
    for folds in joint.partitions():
        trials: dict[str, list[baseline.Trials]] = {
            name: [] for name in ("joint", "coherence", "phase", "fusion", "mixed")
        }
        for test in folds:
            model = cohort.fit(np.delete(np.arange(32), test))
            base = model.base.pool(cohort.opened[test], cohort.closed[test])
            currents = model.pool(
                base,
                (
                    cohort.shape[test].transpose(2, 0, 1, 3, 4),
                    cohort.coherence[test].transpose(2, 0, 1, 3, 4),
                    cohort.lag[test].transpose(2, 0, 1, 3, 4),
                ),
            )
            reference = hann.fit(np.delete(np.arange(32), test))
            original = np.stack(
                [
                    reference.pool(hann.paired[j, k], hann.shape[j, k], hann.phase[j, k])
                    for j in test
                    for k in (0, 1)
                ]
            ).reshape(len(test), 2, -1)
            for name, x in (
                ("joint", base),
                ("coherence", currents),
                ("phase", original),
                ("fusion", combine(original, currents, mixed=False)),
                ("mixed", combine(original, currents, mixed=True)),
            ):
                comparison = x[:, 1] @ x[:, 0].T
                same = np.eye(len(test), dtype=bool)
                trials[name].append(baseline.Trials(comparison[same], comparison[~same]))
        scores.append({name: joint.rates(rows) for name, rows in trials.items()})
    return {
        "scope": "Exploratory fold means. Participants 01–32 informed model selection.",
        "seed": joint.SEED,
        "repeats": len(scores),
        "genuine_per_partition": 32,
        "different_per_partition": 224,
        "means": {
            name: {k: round(float(np.mean([r[name][k] for r in scores])), 6) for k in rates}
            for name, rates in scores[0].items()
        },
    }


def calibrate(model: FourChannelEncoder) -> dict[str, object]:
    """Reissue independent projections per owner. Include both calibration minutes."""
    if CALIBRATION != range(33, 45):
        raise ValueError("Unexpected calibration participants")
    owners = crossday.collect(model, CALIBRATION)
    probes = [
        (j, reading)
        for j, person in enumerate(CALIBRATION)
        for reading in (*owners[j].probes, crossday.capture(model, person, 3, 2))
    ]
    scores: list[float] = []
    for i, owner in enumerate(owners):
        if owner.enrollment is None:
            continue
        for _ in range(sealed.CALIBRATION_DRAWS):
            helper = drift.mask(owner.enrollment, np.zeros(WORD, np.uint8))
            for j, probe in probes:
                if j != i and probe is not None:
                    scores.append(drift._confidence(helper, probe))  # pyright: ignore[reportPrivateUsage]
    if len(scores) < sealed.CALIBRATION_DRAWS / TARGET:
        raise ValueError("Too few usable calibration pairs")
    allowed = int(len(scores) * TARGET)
    cutoff = float(np.nextafter(sorted(scores)[-1 - allowed], np.inf))
    return {
        "cutoff": cutoff,
        "draws": sealed.CALIBRATION_DRAWS,
        "return_minutes": list(CALIBRATION_MINUTES),
        "target": TARGET,
        "comparisons": len(scores),
        "accepted": sum(value >= cutoff for value in scores),
    }


def report(variant: str = "mixed") -> dict[str, object]:
    if TRAIN != range(1, 33) or CALIBRATION != range(33, 45) or HELD_OUT != range(45, 61):
        raise ValueError("Unexpected identity partitions")
    model = encoder(variant)
    cutoff = CUTOFFS[variant]
    galleries = sealed.issue(model, cutoff, 3)
    probes = {
        m: [crossday.capture(model, person, 3, m) for person in HELD_OUT] for m in range(1, 6)
    }
    return {
        "mode": "replay",
        "scope": "Reused public recordings. Offline research only. No liveness or transactions.",
        "dataset": "OpenNeuro ds004148",
        "model": type(model).__name__,
        "training_subjects": len(TRAIN),
        "calibration_subjects": len(CALIBRATION),
        "evaluation_subjects": len(HELD_OUT),
        "conditions": ["open", "closed"],
        "seconds_per_condition": 60,
        "enrollment_sessions": [1, 2],
        "return_session": 3,
        "restore_before_minute": 5,
        "calibration": {
            "cutoff": cutoff,
            "draws": sealed.CALIBRATION_DRAWS,
            **(
                {"return_minutes": list(CALIBRATION_MINUTES), "target": TARGET}
                if variant in STRICT
                else {}
            ),
            "comparisons": 1265 if variant in STRICT else 660,
            "accepted": 6,
        },
        "runs": [sealed.verify(g, probes) for g in galleries],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--development-only", action="store_true")
    mode.add_argument("--calibration-only", action="store_true")
    parser.add_argument("--variant", choices=CUTOFFS, default="mixed")
    args = parser.parse_args()
    if args.development_only:
        print(json.dumps(development(), indent=2, allow_nan=False))
    elif args.calibration_only:
        model = encoder(args.variant)
        result = calibrate(model) if args.variant in STRICT else sealed.calibrate(model)
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        payload = json.dumps(report(args.variant), indent=2, allow_nan=False) + "\n"
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.with_name(f"{args.variant}.local.json").write_text(payload)
        print(payload, end="")
