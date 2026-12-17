"""Create a static, aggregate-only HEROIC demo track. No voltages or model inputs."""

import json
from pathlib import Path

import numpy as np
from noha.muse_recordings import _summaries

from data import muse_capture


def main() -> None:
    tracks = []
    for visit, half in [(2, 0), (4, 0), (4, 1)]:
        epochs = muse_capture.load(5, visit)[half]
        stream = []
        for _, bands in _summaries(epochs)[:60]:
            power = np.mean([list(row.values()) for row in bands.model_dump().values()], axis=0)
            stream.append(np.round(100 * power / power.sum(), 1).tolist())
        tracks.append(stream)
    path = Path("apps/web/src/app/demo/bands.json")
    path.write_text(json.dumps(tracks, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
