"""Deterministic local decisions without EEG, credentials, network requests or sleeps."""

from dataclasses import dataclass

import pytest
from noha.presence import Challenge, Evidence, PresenceMachine
from noha.protocol import Mode, Result


@dataclass
class Clock:
    now: float = 0

    def __call__(self) -> float:
        return self.now


class Session:
    def __init__(self, mode: Mode = "live") -> None:
        self.clock = Clock()
        self.machine = PresenceMachine(
            mode, clock=self.clock, entropy=lambda n: bytes(range(n))
        )

    def window(self, evidence: Evidence = "match") -> None:
        session = self.machine.snapshot().session
        self.clock.now += 1
        self.machine.observe(evidence, session=session, captured_at=self.clock.now)

    def acquire(self) -> Challenge:
        for _ in range(self.machine.ACQUIRE_WINDOWS):
            self.window()
        prompt = self.machine.challenge("order-a")
        assert prompt
        return prompt

    def present(self) -> Result:
        response = Result(
            id=self.acquire().id, passed=True, simulated=self.machine.snapshot().mode != "live"
        )
        assert self.machine.resolve(response, intent="order-a")
        return response


def test_acquisition_requires_distinct_fresh_windows() -> None:
    s = Session()
    m = s.machine
    assert m.snapshot().state == "LOCKED"
    assert m.challenge("order-a") is None
    s.clock.now = 5
    for t in [float("nan"), 1, 2, 6]:
        m.observe("match", session=1, captured_at=t)
    assert m.snapshot().state == "LOCKED"
    s.window()
    first = m.snapshot()
    assert first.state == "ACQUIRING"
    for t in [6, 6, 5.5]:
        m.observe("match", session=1, captured_at=t)
    s.window()
    assert first.since == m.snapshot().since
    assert m.challenge("order-a") is None
    s.window()
    prompt = m.challenge("order-a")
    assert prompt and prompt.pattern == (1, 2, 1)
    assert m.snapshot().state == "CHALLENGE"
    assert m.challenge("order-b") is None
    assert not m.claim_heartbeat(mode="live")


def test_single_use_and_failed_attempt_consumes_new_challenge() -> None:
    s = Session()
    m = s.machine
    accepted = s.present()
    assert not m.resolve(accepted, intent="order-a")
    assert m.snapshot().state == "PRESENT"
    new = m.challenge("order-a")
    assert new and new.id != accepted.id
    assert not m.resolve(accepted, intent="order-a")
    assert m.snapshot().reason == "challenge_failed"
    assert not m.resolve(Result(id=new.id, passed=True, simulated=False), intent="order-a")


@pytest.mark.parametrize(
    ("mode", "intent", "passed", "simulated"),
    [
        ("live", "order-b", True, False),
        ("live", "order-a", False, False),
        ("live", "order-a", True, True),
        ("replay", "order-a", True, False),
        ("mock", "order-a", True, False),
    ],
)
def test_challenge_requires_matching_intent_result_and_mode(
    mode: Mode, intent: str, passed: bool, simulated: bool
) -> None:
    s = Session(mode)
    result = Result(id=s.acquire().id, passed=passed, simulated=simulated)
    assert not s.machine.resolve(result, intent=intent)
    assert s.machine.snapshot().state == "LOCKED"
    assert s.machine.snapshot().reason == "challenge_failed"


def test_challenge_expires_at_deadline_despite_good_contact() -> None:
    s = Session()
    challenge = s.acquire()
    while s.clock.now < challenge.deadline - 1:
        s.window()
    s.clock.now = challenge.deadline
    response = Result(id=challenge.id, passed=True, simulated=False)
    assert not s.machine.resolve(response, intent="order-a")
    assert s.machine.snapshot().reason == "challenge_failed"


@pytest.mark.parametrize("evidence", ["poor_contact", "headset_off", "no_signal", "mismatch"])
def test_interruption_invalidates_pending_response(evidence: Evidence) -> None:
    s = Session()
    challenge = s.acquire()
    s.window(evidence)
    assert s.machine.snapshot().reason == evidence
    result = Result(id=challenge.id, passed=True, simulated=False)
    assert not s.machine.resolve(result, intent="order-a")


def test_freshness_and_heartbeat_do_not_depend_on_a_background_timer() -> None:
    s = Session()
    s.present()
    m = s.machine
    assert m.claim_heartbeat(mode="live")
    assert not m.claim_heartbeat(mode="live")
    for elapsed in range(1, m.LIVENESS_TTL):
        s.window()
        assert m.claim_heartbeat(mode="live") == (elapsed % m.HEARTBEAT_INTERVAL == 0)
    s.clock.now += 1
    assert not m.claim_heartbeat(mode="live")
    assert m.snapshot().reason == "challenge_failed"
    s.present()
    s.clock.now += m.SIGNAL_TTL
    assert not m.claim_heartbeat(mode="live")
    assert m.snapshot().reason == "no_signal"


def test_poor_contact_suspends_beats_and_needs_sustained_recovery() -> None:
    s = Session()
    s.present()
    s.window("poor_contact")
    assert s.machine.snapshot().state == "DEGRADED"
    assert not s.machine.claim_heartbeat(mode="live")
    s.window()
    assert s.machine.snapshot().state == "DEGRADED"
    s.window()
    assert s.machine.snapshot().state == "PRESENT"
    s.window("poor_contact")
    s.window("poor_contact")
    assert s.machine.snapshot().state == "LOCKED"
    assert s.machine.snapshot().reason == "poor_contact"
    s.present()
    s.window("headset_off")
    assert s.machine.snapshot().state == "LOCKED"
    assert not s.machine.claim_heartbeat(mode="live")


def test_source_change_invalidates_prior_session_and_separates_modes() -> None:
    s = Session()
    m = s.machine
    old = m.snapshot().session
    pending = s.acquire()
    assert m.reset("replay") != old
    for _ in range(3):
        s.clock.now += 1
        m.observe("match", session=old, captured_at=s.clock.now)
    assert m.snapshot().state == "LOCKED"
    stale = Result(id=pending.id, passed=True, simulated=True)
    assert not m.resolve(stale, intent="order-a")
    s.present()
    assert not m.claim_heartbeat(mode="live")
    assert m.claim_heartbeat(mode="replay")


def test_throttle_survives_reconnect_and_discards_queued_windows() -> None:
    s = Session()
    m = s.machine
    s.window("mismatch")
    pending = s.acquire()
    assert not m.resolve(Result(id=pending.id, passed=False, simulated=False), intent="order-a")
    s.window("mismatch")
    assert m.snapshot().retry_after == m.COOLDOWN
    session = m.reset("live")
    s.clock.now += m.COOLDOWN - 1
    m.observe("match", session=session, captured_at=s.clock.now)
    assert m.snapshot().retry_after == 1
    s.clock.now += 1
    m.observe("match", session=session, captured_at=s.clock.now - 1)
    assert m.snapshot().state == "LOCKED"
    s.present()
    assert m.snapshot().state == "PRESENT"


def test_clock_regression_fails_closed() -> None:
    s = Session()
    s.present()
    s.clock.now -= 1
    with pytest.raises(ValueError, match="clock"):
        s.machine.claim_heartbeat(mode="live")
    s.clock.now += 1
    assert s.machine.snapshot().state == "LOCKED"


def test_simulated_success_cannot_erase_live_failures() -> None:
    s = Session()
    s.window("mismatch")
    s.window("mismatch")
    s.machine.reset("replay")
    s.present()
    s.machine.reset("live")
    s.window("mismatch")
    assert s.machine.snapshot().retry_after == s.machine.COOLDOWN


def test_contact_only_bridges_an_active_challenge():
    s = Session()
    for _ in range(3):
        s.window("contact")
    assert not s.machine.snapshot().challenge_ready
    prompt = s.acquire()
    for _ in range(5):
        s.window("contact")
    assert s.machine.resolve(
        Result(id=prompt.id, passed=True, simulated=False), intent="order-a"
    )
    for _ in range(3):
        s.window("contact")
    assert s.machine.snapshot().reason == "no_signal"
