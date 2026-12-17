"""Recheck the fixed controls offline. No command-line inputs, live sensors or submissions."""

import sys
from hashlib import sha256
from typing import Literal

import numpy as np
from cryptography.exceptions import InvalidSignature
from noha import protocol as p
from noha.authentication import Denied, Experiment, ReplayProbe
from noha.live import LiveStream
from noha.presence import Challenge, PresenceMachine
from noha.trial import local_intent
from pydantic import TypeAdapter

from data.eegmmidb import load_replay

from . import Receipt, audited_receipts, load_controls

# Integer microvolts on the same four prepared channels used by the local experiment.
_BASELINES = {
    (1, 1): "8858caf985f3c27d1c5d3ba43d50474ab807bd6e168e20aa25a91a2774ab470e",
    (1, 2): "4474fcb7fdca1db86b2767e812d7263827dd2f22c7111975d5251fa726640c25",
    (2, 2): "66dd2c99e060cd1b98273f001ff69bd08649842e49094d996f11dd6d347169fc",
}


def _require(passed: bool) -> None:
    if not passed:
        raise RuntimeError("A required control did not match its expected outcome")


class _ObservedExperiment(Experiment):
    """Observe only the wrong cue result so an earlier rejection cannot pass that check."""

    cue_rejected = False

    def _respond(
        self, source: ReplayProbe | LiveStream, cue: Challenge, session: int
    ) -> p.Result:
        result = super()._respond(source, cue, session)
        if isinstance(source, ReplayProbe) and source.wrong:
            self.cue_rejected = result.simulated and not result.passed
        return result


def _expect_denial(experiment: Experiment, probe: ReplayProbe) -> None:
    try:
        experiment.approve(local_intent(), replay=probe)
    except Denied as exc:
        # An internal error in the local verifier leaves the control inconclusive.
        _require(exc.__context__ is None)
        return
    raise RuntimeError("Unexpected approval in a required negative control")


def check_recordings() -> None:
    for (subject, run), expected in _BASELINES.items():
        uv = load_replay(subject=subject, run=run) * 1e6
        rounded = np.rint(uv)
        _require(uv.shape == (4, 9760) and bool(np.allclose(uv, rounded, atol=1e-6, rtol=0)))
        _require(sha256(rounded.astype("<i4").tobytes()).hexdigest() == expected)
    # The detector independently checks the R03 blink fixture pin.
    experiment = _ObservedExperiment()
    _expect_denial(experiment, ReplayProbe(2, 0))
    _expect_denial(experiment, ReplayProbe(1, 2, wrong=True))
    _require(experiment.cue_rejected)
    for block in (0, 1):
        signed = experiment.approve(
            local_intent(), replay=ReplayProbe(1, block), heartbeat=block == 0
        )
        _require(signed.commitment == experiment.commitment)
    _expect_denial(experiment, ReplayProbe(1, 1))


def check_presence() -> None:
    now = 0.0
    machine = PresenceMachine("replay", clock=lambda: now)
    session = machine.snapshot().session
    for _ in range(3):
        now += 1
        machine.observe("mismatch", session=session, captured_at=now)
    _require(machine.snapshot().retry_after == 30)
    session = machine.reset("replay")
    for _ in range(3):
        now += 1
        machine.observe("match", session=session, captured_at=now)
    _require(machine.snapshot().state == "LOCKED" and machine.snapshot().retry_after == 27)
    _require(machine.challenge("local") is None)
    now += 27
    for _ in range(3):
        now += 1
        machine.observe("match", session=session, captured_at=now)
    cue = machine.challenge("local")
    if cue is None:
        raise RuntimeError("No challenge after cooldown")
    result = p.Result(id=cue.id, passed=True, simulated=True)
    _require(machine.resolve(result, intent=cue.intent) and machine.snapshot().heartbeat_due)
    now += 1
    machine.observe("headset_off", session=session, captured_at=now)
    state = machine.snapshot()
    _require(state.state == "LOCKED" and state.reason == "headset_off")
    _require(not machine.claim_heartbeat(mode="replay"))


def _step(
    scenario: p.Scenario,
    step: str,
    status: Literal["accepted", "blocked"],
    detail: str,
    receipt: Receipt | None = None,
) -> p.Attack:
    return p.Attack(
        runId=f"controls-v1-{scenario}",
        scenario=scenario,
        step=step,
        status=status,
        detail=detail,
        hash=receipt.hash if receipt else None,
    )


def run_controls() -> tuple[p.Attack, ...]:
    """Return a report only after every real, simulated and archived check agrees."""
    expiry, eeg = audited_receipts()
    check_presence()
    check_recordings()
    return (
        _step(
            "impostor",
            "different_participant",
            "blocked",
            "A different participant’s public PhysioNet recording was denied locally.",
        ),
        _step(
            "impostor",
            "simulated_cooldown",
            "blocked",
            "Three simulated mismatches triggered a 30-second local cooldown across reset.",
        ),
        _step(
            "replay",
            "wrong_simulated_cue",
            "blocked",
            "The detector rejected the wrong simulated blink response during local approval.",
        ),
        _step(
            "replay",
            "positive_local",
            "accepted",
            "Positive control. Two distinct public readings with simulated blinks verified locally.",
        ),
        _step(
            "replay",
            "repeated_reading",
            "blocked",
            "Repeating one approved reading for a fresh request was denied in the same process.",
        ),
        _step(
            "replay",
            "positive_payment",
            "accepted",
            "Positive control. Archived TESTNET payment succeeded with replayed PhysioNet data and simulated blinks.",
            eeg["payment"],
        ),
        _step(
            "forged_signature",
            "invalid_signature",
            "blocked",
            "Archived TESTNET invalid-signature control failed 10 seconds after the heartbeat.",
            expiry["invalidSignature"],
        ),
        _step(
            "stale_heartbeat",
            "simulated_headset_off",
            "blocked",
            "A simulated headset-off event locked local presence and stopped heartbeat eligibility.",
        ),
        _step(
            "stale_heartbeat",
            "expired_payment",
            "blocked",
            "Archived TESTNET payment failed 100 seconds after the heartbeat. The window was 90 seconds.",
            expiry["expired"],
        ),
        _step(
            "stale_heartbeat",
            "positive_renewal",
            "accepted",
            "Positive control. Archived TESTNET payment succeeded five seconds after renewal.",
            expiry["restored"],
        ),
    )


def main() -> None:
    if len(sys.argv) != 1:
        raise SystemExit("The fixed control suite takes no arguments.")
    try:
        records = run_controls()
        saved = load_controls()
        _require(not saved or records == saved)
        output = TypeAdapter(tuple[p.Attack, ...]).dump_json(records, indent=2) + b"\n"
    except (Denied, InvalidSignature, ValueError, OSError, RuntimeError, ImportError):
        raise SystemExit(
            "Controls inconclusive. Check the public cache and pinned evidence."
        ) from None
    sys.stdout.buffer.write(output)


if __name__ == "__main__":
    main()
