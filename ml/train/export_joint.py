"""Rebuild the shared cross-day projection without any individual EEG templates."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from noha.encoder import Matrix
from noha.joint import JointEncoder

from ml.train import joint


def coefficients(model: JointEncoder) -> dict[str, Matrix]:
    result: dict[str, Matrix] = {}
    for name in ("paired", "opened", "closed"):
        view = getattr(model, name)
        for branch in ("spatial", "temporal"):
            projection = getattr(view, branch)
            for field in ("median", "scale", "center", "whitening"):
                result[f"{name}.{branch}.{field}"] = getattr(projection, field)
    return result


def export(model: JointEncoder, path: Path) -> None:
    record = {
        "version": "noha-joint-v1",
        "source": "Wang et al., OpenNeuro ds004148 (CC0), participants 01–32",
        "coefficients": {k: v.tolist() for k, v in coefficients(model).items()},
    }
    data = json.dumps(record, allow_nan=False, separators=(",", ":")).encode() + b"\n"
    with path.open("xb") as output:
        output.write(data)
    print(f"Saved {path.name} · SHA-256 {sha256(data).hexdigest()}")


def check(model: JointEncoder) -> None:
    from noha.recordings import load_joint

    frozen = coefficients(load_joint())
    for name, values in coefficients(model).items():
        # LAPACK implementations may differ in their least significant digits.
        np.testing.assert_allclose(values, frozen[name], atol=1e-9, rtol=1e-9, err_msg=name)
    print("All six shared projections match the rebuilt joint model.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--output", type=Path, help="Create a new JSON model file")
    args = parser.parse_args()
    trained = joint.train()
    if args.check:
        check(trained)
    else:
        export(trained, args.output)
