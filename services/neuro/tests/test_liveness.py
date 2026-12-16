"""Blink detector checks using synthetic waveforms and optional public replay only."""

from itertools import product

import numpy as np
import pytest
from noha import blink_replay
from noha.liveness import LENGTH, SLOT, Samples, detect
from noha.presence import Challenge, PresenceMachine
from noha.protocol import Mode, Result

from data.eegmmidb import CACHE, load_replay

PATTERNS = tuple(product((1, 2), repeat=3))
CUE = Challenge("test-only", "rehearsal", (1, 2, 1), 10)


def synthetic() -> Samples:
    """Deterministic engineering fixture, never evidence of live performance."""
    samples = np.random.default_rng(51).normal(0, 4e-6, size=(4, LENGTH))
    for center in (112, SLOT + 72, SLOT + 175, 2 * SLOT + 98):
        shape = np.exp(-0.5 * ((np.arange(LENGTH) - center) / 10) ** 2)
        samples[:2] += 140e-6 * shape
    return samples


def test_only_one_pattern_matches_the_fixture() -> None:
    samples = synthetic()
    original = samples.copy()
    for counts in PATTERNS:
        challenge = Challenge(CUE.id, CUE.intent, counts, CUE.deadline)
        result = detect(challenge, samples, simulated=True)
        assert result == Result(id=CUE.id, passed=counts == CUE.pattern, simulated=True)
    np.testing.assert_array_equal(samples, original)


@pytest.mark.parametrize("mode", ["replay", "live"])
def test_replay_decision_is_single_use_and_excluded_from_live_sessions(mode: Mode) -> None:
    now = 0.0
    machine = PresenceMachine(mode, clock=lambda: now, entropy=lambda size: bytes(range(size)))
    for _ in range(machine.ACQUIRE_WINDOWS):
        now += 1
        machine.observe("match", session=1, captured_at=now)
    challenge = machine.challenge(CUE.intent)
    assert challenge and challenge.pattern == CUE.pattern
    result = detect(challenge, synthetic(), simulated=True)
    assert machine.resolve(result, intent=challenge.intent) == (mode == "replay")
    assert not machine.resolve(result, intent=challenge.intent)
    assert not machine.claim_heartbeat(mode="live")


@pytest.mark.parametrize("invalid", [np.inf, np.nan, 0.002, -0.002])
def test_invalid_signal_fails_closed(invalid: float) -> None:
    samples = synthetic()
    samples[2, 7] = invalid
    assert detect(CUE, samples) == Result(id=CUE.id, passed=False, simulated=False)


def test_reject_missing_data_poor_contact_and_wrong_channels() -> None:
    original = synthetic()
    for invalid in (original[:3], original[:, :-1], original.T, original * 1e6):
        assert not detect(CUE, invalid, simulated=True).passed
    for index in range(4):
        samples = original.copy()
        samples[index, 40:55] = 0
        assert not detect(CUE, samples, simulated=True).passed
    duplicated = original.copy()
    duplicated[2:] = original[:2]
    bridged = original.copy()
    bridged[1] = original[0]
    unilateral = original.copy()
    unilateral[1] = original[3]
    delayed = original.copy()
    delayed[1] = np.roll(delayed[1], 20)
    boundary = np.roll(original, -110, axis=1)
    for artifact in (duplicated, bridged, unilateral, delayed, boundary):
        assert not detect(CUE, artifact, simulated=True).passed
    malformed = Challenge("bad", "bad", (0, 0, 0), 12)
    assert not detect(malformed, original, simulated=True).passed


def test_only_pinned_public_replays_are_eligible(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValueError, match="No public"):
        blink_replay.simulated_response(CUE, subject=3)

    def altered(**_: int) -> Samples:
        return np.zeros((4, 20000))

    monkeypatch.setattr(blink_replay, "load_replay", altered)
    with pytest.raises(ValueError, match="Unexpected"):
        blink_replay.simulated_response(CUE, subject=1)


@pytest.mark.slow
@pytest.mark.parametrize("subject", [1, 2])
def test_all_public_demo_cues(subject: int) -> None:
    if not (CACHE / f"S{subject:03}R03_raw.fif").exists():
        pytest.skip("Prepare the public R03 recordings per docs/LIVENESS.md")
    expected = wrong = 0
    for pattern in PATTERNS:
        cue = Challenge(CUE.id, CUE.intent, pattern, CUE.deadline)
        right = blink_replay.simulated_response(cue, subject=subject)
        other = blink_replay.simulated_response(cue, subject=subject, wrong=True)
        assert right.id == other.id == CUE.id
        assert right.simulated and other.simulated
        expected += int(right.passed)
        wrong += int(other.passed)
    print(f"S{subject:03}R03 simulated: {expected}/{len(PATTERNS)} expected, {wrong} wrong")
    assert expected == len(PATTERNS) and wrong == 0


@pytest.mark.slow
@pytest.mark.parametrize(("run", "observed_matches"), [(1, 1), (2, 0)])
def test_unprompted_signals(run: int, observed_matches: int) -> None:
    """Reproduce the published coincidence count, including accidental matches."""
    subjects = range(3, 15)
    if not all((CACHE / f"S{s:03}R{run:02}_raw.fif").exists() for s in subjects):
        pytest.skip("Prepare the public baselines per docs/LIVENESS.md")
    windows = matches = 0
    for subject in subjects:
        data = load_replay(subject=subject, run=run)
        for offset in range(0, data.shape[1] - LENGTH + 1, LENGTH):
            windows += 1
            samples = data[:, offset : offset + LENGTH]
            for counts in PATTERNS:
                cue = Challenge(CUE.id, CUE.intent, counts, CUE.deadline)
                matches += int(detect(cue, samples, simulated=True).passed)
    print(
        f"R{run:02} unprompted: {windows} windows, {matches}/{windows * len(PATTERNS)} matches"
    )
    assert (windows, matches) == (156, observed_matches)
