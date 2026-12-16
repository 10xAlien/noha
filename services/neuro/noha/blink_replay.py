"""Rehearse cues with fixed public clips only. Never export samples or live results."""

from hashlib import sha256

import numpy as np

from data.eegmmidb import load_replay

from .liveness import SLOT, Samples, detect
from .presence import Challenge
from .protocol import Result

# Pinned R03 public fixtures only. These are manually selected blink-like excursions,
# not verified blink annotations. Each pair supplies one slot, with no amplitude edits.
_CLIPS = {
    1: (
        "81b8737010a2382f34260396ab4ac70031edf875d2f596781cfbd19c5d7695f1",
        ((1135, 2727), (3260, 3724), (4544, 5604)),
    ),
    2: (
        "7a3babaf1b9158a9f895409f85e238f1abedac534df9c50b70f6a0183bb3be22",
        ((506, 1572), (4503, 5049), (7697, 12113)),
    ),
}


def simulated_response(challenge: Challenge, *, subject: int, wrong: bool = False) -> Result:
    """Run the normal detector on the labeled demo subject's separate R03 clips."""
    if subject not in _CLIPS:
        raise ValueError("No public blink fixture for this subject")
    expected, centers = _CLIPS[subject]
    if len(challenge.pattern) != len(centers) or any(
        n not in (1, 2) for n in challenge.pattern
    ):
        raise ValueError("Unsupported replay cue")
    try:
        recording = load_replay(subject=subject, run=3)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError("Public blink fixture unavailable") from exc
    # EDF uses integer microvolts. Reject altered or unrelated recordings.
    if recording.ndim != 2 or recording.shape[0] != 4 or not np.all(np.abs(recording) < 0.001):
        raise ValueError("Unexpected blink fixture signal")
    microvolts = recording * 1e6
    if not np.allclose(microvolts, np.rint(microvolts), atol=1e-6, rtol=0):
        raise ValueError("Unexpected blink fixture values")
    if sha256(np.rint(microvolts).astype("<i4").tobytes()).hexdigest() != expected:
        raise ValueError("Unexpected blink fixture content")

    parts: list[Samples] = []
    for index, (count, pair) in enumerate(zip(challenge.pattern, centers, strict=True)):
        if wrong and index == 0:
            count = 3 - count
        half = SLOT // (2 * count)
        for center in pair[:count]:
            parts.append(recording[:, center - half : center + half])
    return detect(challenge, np.concatenate(parts, axis=1), simulated=True)
