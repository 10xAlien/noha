"""One in-memory experimental credential. Only the local CLI owns this object."""

from hashlib import sha256
from secrets import token_bytes
from time import monotonic
from typing import Literal

import numpy as np
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey

from data.eegmmidb import load_replay

from .blink_replay import simulated_response
from .encoder import SAMPLE_RATE as HZ
from .encoder import Encoder, Matrix
from .live import LiveStream
from .liveness import detect
from .matching import CHECKS, ENROLL, HOP, PROBE, step, usable
from .presence import Challenge, PresenceMachine
from .protocol import Result
from .vault.gate import Credential, UnlockError
from .vault.projection import warm_decoder
from .vault.signing import CONTEXT, Signature


class Denied(Exception):
    """Do not disclose the failing factor or expose a score."""


class ReplayProbe:
    """Consume exactly one fixed, non-overlapping public test segment."""

    def __init__(self, subject: int, block: int, *, wrong: bool = False):
        if subject not in (1, 2) or block not in (0, 1, 2):
            raise ValueError("Unknown public recording")
        self.subject, self.wrong = subject, wrong
        width = PROBE * HZ
        self._samples = load_replay(subject=subject, run=2)[
            :, block * width : (block + 1) * width
        ]
        self._position = 0
        self.captured_at = 0.0

    def read(self, seconds: int, *, fresh: bool) -> Matrix:
        """Advance without looping at the boundary or padding missing data."""
        if fresh != (self._position == 0):
            raise Denied
        start = self._position
        self._position += seconds * HZ
        self.captured_at = monotonic()
        return self._samples[:, start : self._position]


def _fingerprints(data: Matrix) -> set[bytes]:
    # Block literal one-second copies in this process only. An edited or shifted
    # replay can evade this check, so it cannot authenticate a sensor.
    seconds = data.reshape(4, -1, HZ).transpose(1, 0, 2)
    tags = {sha256(second.astype("<f8").tobytes()).digest() for second in seconds}
    if len(tags) != len(seconds):
        raise Denied
    return tags


class Experiment:
    """Keep template, sealed credential and device factor transient and source-bound."""

    def __init__(self, stream: LiveStream | None = None):
        self._stream = stream
        self._mode: Literal["replay", "live"] = "live" if stream is not None else "replay"
        self._machine = PresenceMachine(self._mode)
        self._model = Encoder.load()
        self._used: set[bytes] = set()
        enrollment = (
            load_replay(subject=1, run=1)[:, : ENROLL * HZ]
            if stream is None
            else stream.read(ENROLL)
        )
        if enrollment.shape != (4, ENROLL * HZ) or not usable(enrollment):
            raise Denied
        self._seen = _fingerprints(enrollment)
        self._template = self._model.embed(enrollment)
        blocks = [self._model.embed(x) for x in np.split(enrollment, ENROLL // PROBE, axis=1)]
        self._device = token_bytes(32)
        self._credential = Credential.enroll(blocks, self._device)
        warm_decoder()

    @property
    def commitment(self) -> bytes:
        """Only this public-key hash is needed before constructing an account."""
        return self._credential.commitment

    def _acquire(self, source: ReplayProbe | LiveStream, session: int) -> Matrix:
        samples = np.empty((4, PROBE * HZ), dtype=np.float64)
        for end in range(HOP, PROBE + 1, HOP):
            block = source.read(HOP, fresh=end == HOP)
            if block.shape != (4, HOP * HZ) or not usable(block):
                self._machine.observe(
                    "poor_contact", session=session, captured_at=source.captured_at
                )
                raise Denied
            tags = _fingerprints(block)
            if self._seen & tags:
                raise Denied
            self._seen.update(tags)
            samples[:, (end - HOP) * HZ : end * HZ] = block
            if end not in CHECKS:
                continue
            passed = step(self._model, self._template, samples[:, : end * HZ])
            self._machine.observe(
                "match" if passed else "mismatch",
                session=session,
                captured_at=source.captured_at,
            )
            if not passed:
                raise Denied
        return self._model.embed(samples)

    def _respond(
        self, source: ReplayProbe | LiveStream, cue: Challenge, session: int
    ) -> Result:
        if isinstance(source, ReplayProbe):
            return simulated_response(cue, subject=source.subject, wrong=source.wrong)
        slots: list[Matrix] = []
        for index, count in enumerate(cue.pattern):
            print(f"Blink now × {count}", flush=True)
            slots.append(source.read(1.5, fresh=index == 0))
            self._machine.observe("contact", session=session, captured_at=source.captured_at)
            if self._machine.snapshot().state != "CHALLENGE":
                raise Denied
        return detect(cue, np.concatenate(slots, axis=1))

    def approve(
        self, digest: bytes, *, replay: ReplayProbe | None = None, heartbeat: bool = False
    ) -> Signature:
        """Use new identity evidence and a single-use cue for exactly one local intent."""
        source = self._stream if replay is None else replay
        if source is None or (self._stream is not None and replay is not None):
            raise Denied
        if len(digest) != 32 or digest in self._used or self._machine.snapshot().retry_after:
            raise Denied
        self._used.add(digest)
        session = self._machine.reset(self._mode)
        try:
            candidate = self._acquire(source, session)
            intent = ("heartbeat/" if heartbeat else "approval/") + digest.hex()
            cue = self._machine.challenge(intent)
            if cue is None or not self._machine.resolve(
                self._respond(source, cue, session), intent=intent
            ):
                raise Denied
            if heartbeat and not self._machine.claim_heartbeat(mode=self._mode):
                raise Denied
            # The decoder gets the probe, never an enrollment vector or corrected template.
            signed = self._credential.sign(candidate, self._device, digest)
            if (
                signed.commitment != self.commitment
                or self._machine.snapshot().state != "PRESENT"
            ):
                raise Denied
            key = MLDSA44PublicKey.from_public_bytes(signed.public_key)
            key.verify(signed.signature, digest, CONTEXT)
            return signed
        except (ValueError, UnlockError, np.linalg.LinAlgError):
            raise Denied from None
        finally:
            # No outstanding capability survives a disconnect, denial or completed call.
            self._machine.reset(self._mode)
