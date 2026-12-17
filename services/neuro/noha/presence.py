"""Local, single-owner presence state. All times here are monotonic seconds."""

from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite
from secrets import token_bytes
from time import monotonic
from typing import Literal

from .protocol import Mode, Reason, Result, State

type Evidence = Literal[
    "match", "mismatch", "poor_contact", "headset_off", "no_signal", "contact"
]


@dataclass(frozen=True, slots=True)
class Challenge:
    """Local challenge, including the operation whose result may be consumed once."""

    id: str
    intent: str
    pattern: tuple[int, ...]
    deadline: float


@dataclass(frozen=True, slots=True)
class Snapshot:
    """Local decisions only. This snapshot contains no scores or raw signals."""

    mode: Mode
    state: State
    reason: Reason | None
    since: float
    session: int
    challenge_ready: bool
    heartbeat_due: bool
    retry_after: float


class PresenceMachine:
    """Serialize trusted sensor, challenge and timer events in one engine task."""

    SIGNAL_TTL = 3
    CHALLENGE_TTL = 6
    LIVENESS_TTL = 60
    HEARTBEAT_INTERVAL = 30
    MAX_FAILURES = 3
    COOLDOWN = 30
    ACQUIRE_WINDOWS = 3
    RECOVER_WINDOWS = 2

    def __init__(
        self,
        mode: Mode,
        *,
        clock: Callable[[], float] = monotonic,
        entropy: Callable[[int], bytes] = token_bytes,
    ) -> None:
        self._clock = clock
        self._entropy = entropy
        self._mode: Mode = mode
        self._last_time = self._since = self._started = clock()
        if not isfinite(self._started):
            raise ValueError("Invalid monotonic clock")
        self._session = 1
        self._serial = self._failures = self._good = 0
        self._blocked_until = self._next_beat = self._live_until = self._started
        self._sample: float | None = None
        self._pending: Challenge | None = None
        self._state: State = "LOCKED"
        self._reason: Reason | None = "no_signal"

    def _transition(self, now: float, state: State, reason: Reason | None = None) -> None:
        if (self._state, self._reason) != (state, reason):
            self._state, self._reason, self._since = state, reason, now

    def _lock(self, now: float, reason: Reason, *, failed: bool = False) -> None:
        if failed or self._pending is not None:
            self._failures += 1
            if self._failures >= self.MAX_FAILURES:
                self._blocked_until = now + self.COOLDOWN
                self._failures = 0
        self._good = 0
        self._pending = None
        self._live_until = now
        self._transition(now, "LOCKED", reason)

    def _tick(self) -> float:
        now = self._clock()
        if not isfinite(now) or now < self._last_time:
            self._lock(self._last_time, "no_signal")
            raise ValueError("Invalid monotonic clock")
        self._last_time = now
        if self._pending is not None and now >= self._pending.deadline:
            self._lock(now, "challenge_failed")
        elif (
            self._state != "LOCKED"
            and self._sample is not None
            and now - self._sample >= self.SIGNAL_TTL
        ):
            self._lock(now, "no_signal")
        elif self._state in ("PRESENT", "DEGRADED") and now >= self._live_until:
            self._lock(now, "challenge_failed")
        return now

    def reset(self, mode: Mode) -> int:
        """Invalidate queued samples and pending operations without clearing throttles."""
        now = self._tick()
        self._lock(now, "no_signal")
        self._mode, self._started, self._sample = mode, now, None
        self._session += 1
        return self._session

    def observe(self, evidence: Evidence, *, session: int, captured_at: float) -> None:
        """Count only new windows from the selected source in the current session."""
        now = self._tick()
        if session != self._session or now < self._blocked_until:
            return
        if evidence in ("headset_off", "no_signal"):
            self._lock(now, evidence)
            self._sample = now
            return
        if not isfinite(captured_at) or not self._started <= captured_at <= now:
            return
        if self._sample is not None and captured_at <= self._sample:
            return
        if now - captured_at >= self.SIGNAL_TTL or captured_at < self._blocked_until:
            return
        if evidence == "contact":
            # A blink slot confirms continuity but cannot extend presence or add matches.
            if self._state == "CHALLENGE":
                self._sample = captured_at
            return
        self._sample = captured_at
        if evidence == "mismatch":
            self._lock(now, "mismatch", failed=True)
        elif evidence == "poor_contact":
            self._good = 0
            if self._state == "PRESENT":
                self._transition(now, "DEGRADED", "poor_contact")
            else:
                self._lock(now, "poor_contact")
        elif evidence == "match":
            self._good = min(self.ACQUIRE_WINDOWS, self._good + 1)
            if self._state == "LOCKED":
                self._transition(now, "ACQUIRING")
            elif self._state == "DEGRADED" and self._good >= self.RECOVER_WINDOWS:
                self._transition(now, "PRESENT")
        else:
            self._lock(now, "no_signal")

    def snapshot(self) -> Snapshot:
        """Expire stale state even when no more windows arrive."""
        now = self._tick()
        ready = self._state == "PRESENT" or (
            self._state == "ACQUIRING" and self._good >= self.ACQUIRE_WINDOWS
        )
        return Snapshot(
            mode=self._mode,
            state=self._state,
            reason=self._reason,
            since=self._since,
            session=self._session,
            challenge_ready=ready,
            heartbeat_due=self._state == "PRESENT" and now >= self._next_beat,
            retry_after=max(0.0, self._blocked_until - now),
        )

    def challenge(self, intent: str) -> Challenge | None:
        """Suspend heartbeat eligibility while waiting for a fresh local response."""
        if not intent or not self.snapshot().challenge_ready:
            return None
        random = self._entropy(19)
        if len(random) != 19:
            raise ValueError("Invalid challenge entropy")
        self._serial += 1
        now = self._last_time
        self._pending = Challenge(
            id=f"{random[:16].hex()}-{self._serial}",
            intent=intent,
            pattern=tuple(1 + (value & 1) for value in random[16:]),
            deadline=now + self.CHALLENGE_TTL,
        )
        self._transition(now, "CHALLENGE")
        return self._pending

    def resolve(self, result: Result, *, intent: str) -> bool:
        """Consume the first detector result, including a mismatched or failed attempt."""
        now = self._tick()
        pending = self._pending
        if pending is None:
            return False
        if (
            pending.id != result.id
            or pending.intent != intent
            or not result.passed
            or result.simulated != (self._mode != "live")
        ):
            self._lock(now, "challenge_failed")
            return False
        self._pending = None
        # A successful simulation cannot erase failures from a live session.
        if self._mode == "live":
            self._failures = 0
        self._live_until = now + self.LIVENESS_TTL
        self._transition(now, "PRESENT")
        return True

    def claim_heartbeat(self, *, mode: Mode) -> bool:
        """Reserve one local timer slot. No signing, sending or chain acknowledgment."""
        status = self.snapshot()
        if not status.heartbeat_due or mode != status.mode:
            return False
        self._next_beat = self._last_time + self.HEARTBEAT_INTERVAL
        return True
