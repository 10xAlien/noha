"""Run a local EEG experiment. No transaction submission or persistent credentials."""

import argparse
from hashlib import sha256
from secrets import token_bytes

from .authentication import Denied, Experiment, ReplayProbe
from .live import LiveError, open_stream


def local_intent() -> bytes:
    """Generate a fresh local-only proof request, unrelated to any chain payload."""
    return sha256(b"noha/local-proof/v1" + token_bytes(32)).digest()


def controlled_replay() -> Experiment:
    """Stop if another subject or a deliberately wrong simulated cue succeeds."""
    print("REPLAYED · PhysioNet EEGMMIDB · T9/T10 proxies · simulated blink response")
    print("Enrolling on S001R01 · 60 s eyes open", flush=True)
    experiment = Experiment()
    for label, probe in (
        ("Different participant S002R02", ReplayProbe(2, 0)),
        ("Wrong simulated response on S001R02 · 40–60 s", ReplayProbe(1, 2, wrong=True)),
    ):
        try:
            experiment.approve(local_intent(), replay=probe)
        except Denied:
            print(f"{label} · DENIED", flush=True)
        else:
            raise RuntimeError("Unexpected acceptance in a required negative control")
    return experiment


def replay_trial() -> None:
    """Verify two disjoint readings, then ensure a literal repeat cannot sign again."""
    experiment = controlled_replay()
    for i in (0, 1):
        experiment.approve(local_intent(), replay=ReplayProbe(1, i), heartbeat=i == 0)
        print(
            f"S001R02 · {20 * i}–{20 * (i + 1)} s eyes closed · ML-DSA signature verified",
            flush=True,
        )
    try:
        experiment.approve(local_intent(), replay=ReplayProbe(1, 1))
    except Denied:
        print("Repeated block in the same process · DENIED")
    else:
        raise RuntimeError("Unexpected acceptance of a repeated block")


def live_trial() -> None:
    """Require active local consent before resolving the named EEG outlet."""
    print("LIVE EXPERIMENT · EEG from one local LSL stream, temporary in-memory enrollment.")
    print("This signs one random local proof. No recording, payment, or upload by Noha.")
    print("The publisher must also be local and isolated. Accuracy on headsets is unknown.")
    if input("Type I CONSENT to use your own EEG for this experiment: ") != "I CONSENT":
        raise SystemExit("Cancelled before opening a stream.")
    name = input("Exact local EEG outlet name: ")
    with open_stream(name) as stream:
        print("Enrollment · keep your eyes open and rest for 60 seconds.", flush=True)
        experiment = Experiment(stream)
        input(
            "Press Enter to start a separate 20-second sample. Follow three blink cues afterward. "
        )
        print("Sampling now · rest with eyes open.", flush=True)
        experiment.approve(local_intent())
        print("LIVE INPUT · local ML-DSA proof verified. The sensor itself is unverified.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live", action="store_true", help="prompt for consent and a local stream"
    )
    args = parser.parse_args()
    try:
        if args.live:
            live_trial()
        else:
            replay_trial()
    except (Denied, LiveError, ValueError, OSError, EOFError):
        parser.exit(
            1, "Experiment stopped. No approval. Check the selected source and signal.\n"
        )


if __name__ == "__main__":
    main()
