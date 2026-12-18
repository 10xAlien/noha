"""Rebuild public replay features only. PYTHONPATH=services/neuro:. .venv/bin/python -m scripts.browser_replay"""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from noha import alertness, muse_v4_2
from noha.encoder import SAMPLE_RATE
from noha.matching import HOP

from data import boas, heroic, muse_single
from ml.eval import awake

WEB = Path(__file__).resolve().parents[1] / "apps/web"
# Screened HEROIC examples from ml/MUSE_V4_2.md. This is a demo selection, not a study.
EXAMPLES = {5: [4, 5], 2: [4, 5], 11: [4, 5], 3: [4], 4: [5], 6: [4], 7: [4], 12: [5]}


def identity() -> list[dict]:
    model = muse_v4_2.public_model()
    recordings = []
    for person, visits in EXAMPLES.items():
        days = heroic.days(person)
        for visit in [2, *visits]:
            pair = muse_single.load(person, visit)
            embeddings = (
                model.enroll(pair) if visit == 2 else np.stack([model.probe(x) for x in pair])
            )
            # Fixed precision signed coefficients, one vector for each disjoint reading.
            recordings.append(
                {
                    "person": person,
                    "visit": visit,
                    "day": days[visit - 1],
                    "epochs": list(map(len, pair)),
                    "vectors": np.rint(1e6 * embeddings).astype(int).tolist(),
                }
            )
    return recordings


def wake() -> dict:
    # HEROIC sessions lack sleep-stage labels. Replay the separate, independently scored
    # BOAS night used in ml/AWAKE.md. Retain only the 11 pairs of logit margins.
    model = alertness.WakeModel.load()
    data, labels = boas.load(8)
    samples = data.transpose(1, 0, 2).reshape(2, -1)
    for second in range(0, len(labels) * 30 - 79, HOP):
        if np.any(labels[second // 30 : (second + 79) // 30 + 1] != 0):
            continue
        clip = samples[:, second * SAMPLE_RATE : (second + 80) * SAMPLE_RATE]
        if awake.screen(clip, model)["strict"][0]:
            vectors = awake._vectors(awake._windows(clip))
            margins, _ = awake._scores(vectors, model)
            return {
                "start": second,
                "cutoff": model.margin,
                "pairs": np.column_stack((margins[: awake.STEPS], margins[awake.SHIFT :]))
                .round(6)
                .tolist(),
            }
    raise ValueError("Expected a strict 80-second wake sequence")


def main() -> None:
    asset = {
        "identitySource": "Richard Sugden (2024), HEROIC, CC BY 4.0, "
        "https://doi.org/10.5281/zenodo.11493897, Muse v4.2 embeddings by Noha",
        "identitySHA256": heroic.SHA256,
        "wakeSource": "López-Larraz et al., Bitbrain Open Access Sleep, CC0, "
        "https://doi.org/10.18112/openneuro.ds005555.v1.1.3, headband wake margins by Noha",
        "wakeSHA256": {k: v for k, v in boas.HASHES.items() if k.startswith("sub-8_")},
        "wakeModelSHA256": sha256(alertness.WEARABLE.read_bytes()).hexdigest(),
        "wake": wake(),
        "recordings": identity(),
    }
    content = json.dumps(asset, separators=(",", ":"), allow_nan=False).encode() + b"\n"
    digest = sha256(content).hexdigest()
    (WEB / "public/evidence/replay-v1.json").write_bytes(content)
    pin = {"sha256": digest, "participants": list(EXAMPLES), "visits": EXAMPLES}
    (WEB / "src/lib/browser/replay-manifest.json").write_text(json.dumps(pin, indent=2) + "\n")
    print(f"{digest}  replay-v1.json")


if __name__ == "__main__":
    main()
