"""Small offline negative controls for the UI. Only the named fixture can be selected."""

from hashlib import sha256
from hmac import compare_digest
from pathlib import Path

import numpy as np
from cryptography.exceptions import InvalidSignature, InvalidTag, UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from noha import liveness, matching
from noha import protocol as p
from noha.allowance import WINDOW_SECONDS, fresh
from noha.encoder import SAMPLE_RATE, Encoder, Matrix
from noha.presence import Challenge, PresenceMachine
from noha.vault.signing import CONTEXT, Signature

PUBLIC_VECTOR = Path(__file__).resolve().parents[2] / "services/neuro/tests/mldsa44.bin"

CHECKS: dict[p.Scenario, str] = {
    "impostor": "A second synthetic signal fell outside the calibrated matcher threshold.",
    "replay": "Repeated timestamps contributed only one match. No challenge opened.",
    "synthetic": "The blink detector rejected a four-channel flatline.",
    "edited": "Signal quality rejected an abrupt jump in one channel.",
    "stolen_device": "The locked session could not claim a heartbeat.",
    "helper_leak": "AES-GCM rejected a changed encrypted helper fixture.",
    "forged_signature": "ML-DSA-44 verification rejected the altered test signature.",
    "signature_replay": "The test signature verified only against its original request digest.",
    "stale_heartbeat": "The mock presence window expired before the 91-second check.",
    "fee_payer": "Simulated payer compromise. The payer identifier did not match the wallet signer.",
}


def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("Fixture check failed")


def _noise(seed: int, seconds: int, *, other: bool = False) -> Matrix:
    # Two arbitrary amplitude profiles, unrelated to any recorded participant.
    levels = np.array([5, 6, 20, 22], dtype=np.float64)
    noise = np.random.default_rng(seed).normal(size=(4, seconds * SAMPLE_RATE))
    return noise * (levels[::-1] if other else levels)[:, None] * 1e-6


def _signature_check(scenario: p.Scenario) -> bool:
    # Public Soroban test vector. Verify the original before each negative control.
    raw = PUBLIC_VECTOR.read_bytes()
    _require(len(raw) == 32 + 1312 + 2420)
    digest = raw[:32]
    vector = Signature(raw[32:1344], raw[1344:])
    key = MLDSA44PublicKey.from_public_bytes(vector.public_key)
    key.verify(vector.signature, digest, CONTEXT)
    if scenario == "fee_payer":
        # Assume the payer role is compromised. Only compare public signer identifiers.
        payer = sha256(b"mock payer").digest()
        return compare_digest(sha256(payer).digest(), vector.commitment)
    signature = vector.signature
    if scenario == "signature_replay":
        digest = sha256(b"different fixture request").digest()
    else:
        signature = bytes([signature[0] ^ 1]) + signature[1:]
    try:
        key.verify(signature, digest, CONTEXT)
        return True
    except InvalidSignature:
        return False


def _accepts(scenario: p.Scenario) -> bool:
    """Would this particular invalid fixture be accepted by the tested check?"""
    match scenario:
        case "impostor":
            encoder = Encoder.load()
            template = encoder.embed(_noise(0, matching.ENROLL))
            _require(matching.matches(encoder, template, _noise(1, matching.PROBE)))
            second = _noise(2, matching.PROBE, other=True)
            _require(matching.usable(second))
            return matching.matches(encoder, template, second)
        case "replay":
            machine = PresenceMachine("mock", clock=lambda: 1.0)
            session = machine.snapshot().session
            for _ in range(machine.ACQUIRE_WINDOWS):
                machine.observe("match", session=session, captured_at=1.0)
            _require(machine.snapshot().state == "ACQUIRING")
            return machine.snapshot().challenge_ready
        case "synthetic":
            prompt = Challenge("fixture", "local", (1, 2, 1), 6)
            flat = np.zeros((4, liveness.LENGTH), dtype=np.float64)
            return liveness.detect(prompt, flat, simulated=True).passed
        case "edited":
            sample = _noise(3, 1)
            _require(matching.usable(sample))
            sample[0, SAMPLE_RATE // 2] = 500e-6
            return matching.usable(sample)
        case "stolen_device":
            locked = PresenceMachine("mock")
            return locked.claim_heartbeat(mode="mock")
        case "helper_leak":
            # No vault record. Exercise tag validation on disposable, unrelated bytes.
            cipher = AESGCM(AESGCM.generate_key(bit_length=256))
            nonce = bytes(12)
            record = cipher.encrypt(nonce, b"dummy helper", b"mock")
            _require(cipher.decrypt(nonce, record, b"mock") == b"dummy helper")
            changed = bytes([record[0] ^ 1]) + record[1:]
            try:
                cipher.decrypt(nonce, changed, b"mock")
                return True
            except InvalidTag:
                return False
        case "stale_heartbeat":
            _require(fresh(0, WINDOW_SECONDS * 1000))
            return fresh(0, 91_000)
        case "fee_payer" | "forged_signature" | "signature_replay":
            return _signature_check(scenario)


def run(scenario: p.Scenario, key: str) -> p.Attack:
    result = p.Attack(
        runId=key,
        scenario=scenario,
        step="finish",
        status="error",
        detail="Local fixture unavailable. No outcome recorded.",
    )
    try:
        accepted = _accepts(scenario)
    except (
        OSError,
        ValueError,
        RuntimeError,
        InvalidSignature,
        InvalidTag,
        UnsupportedAlgorithm,
    ):
        # A missing file, invalid positive control or unavailable verifier is never a block.
        return result
    if accepted:
        result.status = "accepted"
        result.detail = "Unexpected acceptance in the local check. No payment attempted."
    else:
        result.status = "blocked"
        result.detail = CHECKS[scenario]
    return result
