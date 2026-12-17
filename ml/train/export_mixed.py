"""Export only shared multitaper and Hann transforms. Reuse the pinned joint base."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from noha.encoder import Matrix
from noha.mixed import MixedEncoder

from ml.train import coherence, export_joint, phase


def train() -> MixedEncoder:
    model = coherence.train()
    return MixedEncoder(phase.train(), model.coherence, model.lag)


def coefficients(model: MixedEncoder) -> dict[str, Matrix]:
    values: dict[str, Matrix] = {}
    for branch, names, pair in (
        ("shape", ("open", "closed"), model.high_resolution.shape),
        ("phase", ("open", "closed"), model.high_resolution.phase),
        ("coherence", ("paired", "closed"), model.coherence),
        ("lag", ("paired", "closed"), model.lag),
    ):
        for name, projection in zip(names, pair, strict=True):
            for field in ("median", "scale", "center", "whitening"):
                values[f"{branch}.{name}.{field}"] = getattr(projection, field)
    return values


def export(model: MixedEncoder, path: Path) -> None:
    record = {
        "version": "noha-mixed-v1",
        "base": "noha-joint-v1",
        "source": "Wang et al., OpenNeuro ds004148 (CC0), participants 01–32",
        "coefficients": {k: v.tolist() for k, v in coefficients(model).items()},
    }
    data = json.dumps(record, allow_nan=False, separators=(",", ":")).encode() + b"\n"
    with path.open("xb") as output:
        output.write(data)
    print(f"Saved {path.name} · SHA-256 {sha256(data).hexdigest()}")


def check(model: MixedEncoder) -> None:
    from noha.recordings import load_mixed

    export_joint.check(model.high_resolution.base)
    frozen = coefficients(load_mixed())
    for name, values in coefficients(model).items():
        np.testing.assert_allclose(values, frozen[name], rtol=1e-9, atol=1e-9, err_msg=name)
    print("All eight additional shared projections match the rebuilt model.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--output", type=Path)
    args = parser.parse_args()
    model = train()
    if args.check:
        check(model)
    else:
        export(model, args.output)
