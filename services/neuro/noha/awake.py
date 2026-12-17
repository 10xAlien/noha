"""Local-only headset monitor. The browser receives status and a public commitment."""

from collections import deque
from collections.abc import Callable
from hashlib import sha256
from math import ceil, isfinite
from secrets import token_bytes
from threading import RLock, Thread
from time import monotonic
from typing import Literal

import numpy as np
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey

from .alertness import EPOCH, Alertness, WakeModel
from .encoder import SAMPLE_RATE as HZ
from .encoder import Encoder, Matrix, normalize
from .live import LiveError, open_stream
from .live_vault import Saved, binding
from .liveness import detect
from .matching import CHECKS, ENROLL, HOP, PROBE, step, usable_channels
from .presence import Challenge, PresenceMachine
from .vault.gate import Credential, UnlockError
from .vault.projection import warm_decoder
from .vault.session_store import SessionStore
from .vault.signing import CONTEXT, Signature

type State = dict[str, object]
type Phase = Literal[
    "off",
    "connecting",
    "scanning",
    "enrolling",
    "enrolled",
    "checking",
    "blink",
    "verified",
    "locked",
]
_CONTACTS = ("AF7", "AF8", "TP9", "TP10")
_BLOCK = HZ // 2
_STALE = 1.25
_ADJUST = "Adjust the headset for contact on all four electrodes."
_WAIT = "Wait for two consecutive awake windows with good contact."


def _tag(block: Matrix) -> bytes:
    return sha256(block.astype("<f8").tobytes()).digest()


class LiveMonitor:
    """One trusted local consumer. Only an explicit start with consent opens the inlet."""

    def __init__(
        self, *, clock: Callable[[], float] = monotonic, store: SessionStore | None = None
    ) -> None:
        self._clock = clock
        self._lock = RLock()
        self._store = store
        self._used: set[bytes] = set()
        self._generation = 0
        self._machine = PresenceMachine("live", clock=clock)
        self._phase: Phase = "off"
        self._reset("off", None)

    def _reset(self, phase: Phase, reason: str | None) -> None:
        self._generation += 1
        self._session = self._machine.reset("live")
        self._phase = phase
        self._reason = reason
        self._contact = dict.fromkeys(_CONTACTS, False)
        self._latest: float | None = None
        self._alertness: Alertness = "unknown"
        self._history: deque[Matrix] = deque(maxlen=ENROLL * 2)
        # Blinks belong to the wake and contact history, never to the identity template.
        self._wake_history: deque[Matrix] = deque(maxlen=4 * EPOCH)
        self._seen: set[bytes] = set()
        self._profile = ""
        self._restored = False
        self._revoke_review()
        self._credential: Credential | None = None
        self._device = b""
        self._template = np.empty(0, dtype=np.float64)
        self._frames = 0
        self._clear_request()

    def _clear_request(self) -> None:
        self._unlocking = False
        self._since = self._clock()
        self._count = 0
        self._digest = b""
        self._cue: Challenge | None = None
        self._blinks: list[Matrix] = []
        self._candidate = np.empty(0, dtype=np.float64)
        self._expiry = 0.0

    @property
    def persistent(self) -> bool:
        return self._store is not None

    def _unlocked(self) -> bool:
        return (
            self._credential is not None
            and self._alertness == "awake"
            and all(self._contact.values())
            and (not self.persistent or self._clock() < self._unlock_until)
        )

    def _revoke_review(self) -> None:
        self._unlock_until = 0.0
        self._review_reference: Matrix | None = None

    def _matches(self, model: Encoder, probe: Matrix) -> bool:
        if not step(model, self._template, probe):
            return False
        if not self._restored or self._unlocking:
            return True
        # A restored review must also pass the same checks against its one-use reference.
        return self._review_reference is not None and step(model, self._review_reference, probe)

    def _finish(self, reason: str | None) -> None:
        self._revoke_review()
        self._clear_request()
        self._session = self._machine.reset("live")
        self._phase = "enrolled" if self._credential else "scanning"
        self._reason = reason

    def start(self, name: str, *, consent: bool) -> State:
        with self._lock:
            if self._phase != "off" or consent is not True or not name.strip():
                raise LiveError(
                    "Stop the current session and confirm consent before connecting."
                )
            self._reset("connecting", None)
            Thread(target=self._run, args=(name, self._generation), daemon=True).start()
            return self.snapshot()

    def stop(self) -> State:
        with self._lock:
            self._reset("off", None)
            return self.snapshot()

    def enroll(self, *, save: bool = False) -> State:
        with self._lock:
            self._expire()
            if self._credential is not None or save is not self.persistent:
                raise LiveError("Check the enrollment and storage consent.")
            if self._phase != "scanning" or not all(self._contact.values()):
                raise LiveError("Wait for contact on all four electrodes.")
            self._phase, self._reason = "enrolling", None
            self._clear_request()
            return self.snapshot()

    def challenge(self) -> State:
        """Request a random local proof. Trusted callers can bind a specific digest instead."""
        return self.submit(token_bytes(32))

    def submit(self, digest: bytes) -> State:
        return self._begin(digest, unlocking=False)

    def unlock(self) -> State:
        """Recover a saved credential for one review. The unlock proof stays in the engine."""
        digest = sha256(b"noha:local:live:unlock:v1\0" + token_bytes(32)).digest()
        return self._begin(digest, unlocking=True)

    def _begin(self, digest: bytes, *, unlocking: bool) -> State:
        with self._lock:
            self._expire()
            if (
                self._phase != "enrolled"
                or not self._credential
                or self._unlocked() == unlocking
                or self._machine.snapshot().retry_after
                or type(digest) is not bytes
                or len(digest) != 32
                or digest in self._used
            ):
                raise LiveError("Wait for enrollment and submit a fresh request.")
            if self._alertness != "awake" or not all(self._contact.values()):
                raise LiveError(_WAIT)
            self._clear_request()
            if unlocking:
                self._revoke_review()
            else:
                # Consume permission to start. Keep its reference through this review only.
                self._unlock_until = 0.0
            self._unlocking = unlocking
            self._session = self._machine.reset("live")
            self._phase, self._reason = "checking", None
            self._digest = digest
            self._used.add(digest)
            return self.snapshot()

    def consume(self, digest: bytes) -> Signature:
        with self._lock:
            self._expire()
            if (
                self._phase != "verified"
                or self._credential is None
                or type(digest) is not bytes
                or self._digest != digest
                or self._alertness != "awake"
                or not all(self._contact.values())
            ):
                if self._phase in ("checking", "blink", "verified"):
                    self._finish("Review a fresh request.")
                raise LiveError("This proof cannot be confirmed.")
            if self._store is not None:
                try:
                    saved = Saved.read(self._store)
                    if saved is None or saved.commitment != self._credential.commitment:
                        raise LiveError("Saved enrollment changed. Reconnect.")
                except LiveError as exc:
                    self._reset("locked", str(exc))
                    raise
                self._expire()
                if self._phase != "verified":
                    raise LiveError("The proof expired. Review a fresh request.")
            try:
                proof = self._credential.sign(self._candidate, self._device, digest)
                if proof.commitment != self._credential.commitment:
                    raise InvalidSignature
                MLDSA44PublicKey.from_public_bytes(proof.public_key).verify(
                    proof.signature, digest, CONTEXT
                )
            except (InvalidSignature, ValueError, UnlockError):
                self._finish("Signature check failed. Review a fresh request.")
                raise LiveError("This proof cannot be confirmed.") from None
            # A slow decoder cannot extend the signal or challenge lifetime.
            self._expire()
            if self._phase != "verified":
                raise LiveError("The proof expired. Review a fresh request.")
            self._finish(None)
            return proof

    def _expire(self) -> None:
        now = self._clock()
        if self._latest is not None and now - self._latest >= _STALE:
            self._reset("locked", "EEG stopped. Reconnect the headset.")
        elif self._phase == "enrolled" and 0 < self._unlock_until <= now:
            self._revoke_review()
        elif self._phase == "verified" and (
            now >= self._expiry or self._machine.snapshot().state != "PRESENT"
        ):
            self._finish("Proof expired. Review a fresh request.")
        elif self._phase == "blink" and self._machine.snapshot().state != "CHALLENGE":
            self._finish("Blink check expired. Review a fresh request.")

    def snapshot(self) -> State:
        with self._lock:
            self._expire()
            slot = len(self._blinks) // 3 if self._cue else None
            progress = 0.0
            if self._phase == "scanning":
                progress = len(self._history) / (ENROLL * 2)
            elif self._phase in ("checking", "enrolling"):
                seconds = PROBE if self._phase == "checking" else ENROLL
                progress = self._count / (seconds * 2)
            elif self._phase == "blink":
                progress = len(self._blinks) / 9
            elif self._phase in ("enrolled", "verified"):
                progress = 1.0
            return {
                "phase": self._phase,
                "contact": self._contact.copy(),
                "alertness": self._alertness,
                "progress": progress,
                "slot": slot + 1 if slot is not None else None,
                "cue": self._cue.pattern[slot] if self._cue and slot is not None else None,
                "reason": self._reason,
                "persistent": self.persistent,
                "unlocked": self._unlocked(),
                "unlockExpiresIn": max(0, ceil(self._unlock_until - self._clock())),
                "enrolled": self._credential is not None,
                "commitment": self._credential.commitment.hex() if self._credential else None,
                "verified": self._phase == "verified",
                "expiresIn": max(0, ceil(self._expiry - self._clock())),
                "retryAfter": ceil(self._machine.snapshot().retry_after),
            }

    def _run(self, name: str, generation: int) -> None:
        try:
            model, wake = Encoder.load(), WakeModel.load()
            warm_decoder()
            with self._lock:
                if self._generation != generation:
                    return
            saved = Saved.read(self._store) if self._store is not None else None
            with self._lock:
                if self._generation != generation:
                    return
            with open_stream(name) as stream:
                with self._lock:
                    if self._generation != generation:
                        return
                    if self.persistent:
                        self._profile = binding(stream.profile)
                    if saved is not None:
                        if saved.binding != self._profile:
                            raise LiveError(
                                "Use the original electrode layout, rate and models."
                            )
                        self._credential = Credential(saved.commitment, saved.sealed)
                        self._device = saved.device
                        self._template = np.asarray(saved.template, dtype=np.float64)
                        self._template.setflags(write=False)
                        self._restored = True
                        self._seen.update(saved.blocks)
                        self._reason = _WAIT
                        del saved
                    self._phase = "scanning"
                fresh = True
                while True:
                    block = stream.read(0.5, fresh=fresh)
                    with self._lock:
                        self._expire()
                        if self._generation != generation:
                            return
                        self._accept(block, stream.captured_at, model, wake)
                        if self._generation != generation:
                            return
                        # Start a new LSL read after publishing the first blink prompt.
                        fresh = self._cue is not None and not self._blinks
        except Exception as exc:  # noqa: BLE001 - a worker fault revokes every capability
            with self._lock:
                if self._generation == generation:
                    message = (
                        str(exc)
                        if isinstance(exc, LiveError)
                        else "EEG check failed. Reconnect."
                    )
                    self._reset("locked", message)

    def _accept(self, block: Matrix, captured: float, model: Encoder, wake: WakeModel) -> None:
        if (
            block.shape != (4, _BLOCK)
            or block.dtype.kind != "f"
            or not np.isfinite(block).all()
            or not isfinite(captured)
            or not 0 <= self._clock() - captured < _STALE
            or (self._latest is not None and captured <= self._latest)
        ):
            raise LiveError("Missing or delayed EEG. Reconnect the headset.")
        self._latest = captured
        tag = _tag(block)
        if tag in self._seen:
            raise LiveError("Repeated EEG detected. Reconnect the headset.")
        self._seen.add(tag)

        # Check contact across the most recent full second, including during the cue.
        previous = self._wake_history[-1] if self._wake_history else None
        if previous is not None:
            status = usable_channels(np.concatenate((previous, block), axis=1))
            self._contact = dict(zip(_CONTACTS, map(bool, status), strict=True))
            if not all(self._contact.values()):
                if self._phase != "scanning":
                    raise LiveError("Electrode contact lost. Reconnect the headset.")
                self._history.clear()
                self._wake_history.clear()
                self._alertness = "unknown"
                self._reason = _ADJUST
                return
            if self._phase == "scanning" and self._reason == _ADJUST:
                self._reason = None

        self._wake_history.append(block)
        if self._phase == "blink":
            # Recheck every half-second, including the final block before a saved
            # unlock signs. A successful blink cannot revive an expired wake decision.
            if not self._check_wake(wake):
                self._finish(_WAIT)
                return
            self._respond(block, captured)
            return

        self._history.append(block)
        self._frames += 1
        # The first block can overlap the command. Count only complete post-request blocks.
        active = self._phase in ("enrolling", "checking")
        if active and captured - 0.5 >= self._since:
            self._count += 1
        final = (self._phase == "enrolling" and self._count == ENROLL * 2) or (
            self._phase == "checking" and self._count == PROBE * 2
        )
        # Each frame is half a second. Require two complete wake epochs, including
        # after a saved enrollment is restored or electrode contact is reacquired.
        hop = self._frames % (2 * HOP) == 0
        if len(self._wake_history) >= 4 * EPOCH and (final or hop or self._phase == "verified"):
            awake = self._check_wake(wake)
            if self._phase == "scanning" and self._credential:
                if awake:
                    self._finish(None)
                else:
                    self._reason = _WAIT
                return
            if self._phase in ("checking", "verified") and not awake:
                self._finish(_WAIT)
                return
            if self._phase == "verified" and hop:
                window = np.concatenate(list(self._history), axis=1)
                matched = self._matches(model, window[:, -PROBE * HZ :])
                self._machine.observe(
                    "match" if matched else "mismatch",
                    session=self._session,
                    captured_at=captured,
                )
                if not matched:
                    self._finish("Identity check failed. Review a fresh request.")
                return
        if self._phase == "enrolling" and final:
            if self._alertness != "awake":
                self._finish(_WAIT)
                return
            data = np.concatenate(list(self._history), axis=1)
            self._template = model.embed(data)
            blocks = [model.embed(part) for part in np.split(data, ENROLL // PROBE, axis=1)]
            self._device = token_bytes(32)
            self._credential = Credential.enroll(blocks, self._device)
            if self._store is not None:
                Saved(
                    version="noha/live-enrollment/v1",
                    binding=self._profile,
                    device=self._device,
                    commitment=self._credential.commitment,
                    sealed=self._credential.sealed,
                    template=self._template.tolist(),
                    blocks=[_tag(frame) for frame in self._history],
                ).write(self._store)
            self._finish(None)
            if self.persistent:
                self._unlock_until = self._clock() + self._machine.LIVENESS_TTL
        elif self._phase == "checking" and self._count in (2 * n for n in CHECKS):
            probe = np.concatenate(list(self._history)[-self._count :], axis=1)
            matched = self._matches(model, probe)
            self._machine.observe(
                "match" if matched else "mismatch", session=self._session, captured_at=captured
            )
            if not matched:
                self._finish("Identity check failed. Review a fresh request.")
            elif final:
                self._candidate = model.embed(probe)
                self._cue = self._machine.challenge(self._digest.hex())
                if self._cue is None:
                    self._finish("Check expired. Review a fresh request.")
                else:
                    self._phase = "blink"

    def _check_wake(self, wake: WakeModel) -> bool:
        self._alertness = wake.gate(np.concatenate(list(self._wake_history), axis=1))
        if self._alertness == "awake":
            if self._reason == _WAIT:
                self._reason = None
            return True
        self._revoke_review()
        if self._phase == "enrolled" and self._reason is None:
            self._reason = _WAIT
        return False

    def _respond(self, block: Matrix, captured: float) -> None:
        if self._cue is None or self._credential is None or self._alertness != "awake":
            self._finish("Review a fresh request.")
            return
        self._blinks.append(block)
        self._machine.observe("contact", session=self._session, captured_at=captured)
        if len(self._blinks) < 9:
            return
        result = detect(self._cue, np.concatenate(self._blinks, axis=1))
        self._cue = None
        self._blinks.clear()
        if not self._machine.resolve(result, intent=self._digest.hex()):
            self._finish("Blink check failed. Review a fresh request.")
            return
        self._expiry = self._clock() + self._machine.LIVENESS_TTL
        self._phase = "verified"
        self._expire()
        if self._unlocking:
            candidate = self._candidate
            try:
                self.consume(self._digest)
            except LiveError:
                # consume already revoked the attempt or locked the entire session.
                return
            if self._restored:
                # Only a verified, fresh unlock contributes. Always start from enrollment.
                self._review_reference = normalize(
                    0.9 * normalize(self._template) + 0.1 * normalize(candidate)
                )
            self._unlock_until = self._clock() + self._machine.LIVENESS_TTL
