"""Local state and signature tests. Synthetic sources never enter the real LSL adapter."""

from contextlib import contextmanager
from hashlib import sha256
from itertools import pairwise
from queue import Queue
from secrets import token_bytes
from threading import Event
from types import SimpleNamespace

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from fastapi.testclient import TestClient
from noha import awake
from noha.alertness import WakeModel, features
from noha.live import LiveError
from noha.live_api import create_app
from noha.live_vault import Saved, erase
from noha.loopback import API, ORIGIN
from noha.vault.keystore import MemoryKeyStore
from noha.vault.session_store import SessionStore
from noha.vault.signing import CONTEXT, sign_digest

from data.sleep_cassette import CACHE, HASHES


class Inlet:
    """Deterministic half-second samples. Advance the acquisition thread only on request."""

    profile = "AF7/AF8/TP9/TP10/256"

    def __init__(self):
        self.rng = np.random.default_rng(41)
        self.base = self.rng.normal(0, 10e-6, (4, 640))
        self.index = 0
        self.captured_at = 1.0
        self.ready = Queue()
        self.blocks = Queue()
        self.closed = Event()
        self.alertness = "awake"

    @contextmanager
    def open(self, name):
        assert name == "test"
        try:
            yield self
        finally:
            self.closed.set()
            self.ready.put(None)

    def read(self, seconds, *, fresh):
        assert seconds == 0.5
        self.ready.put(fresh)
        block = self.blocks.get(timeout=30)
        if block is None:
            raise LiveError("Removed")
        self.captured_at += seconds
        return block

    def send(self, block):
        self.blocks.put(block)
        return self.ready.get(timeout=30)

    def rest(self, count):
        for _ in range(count):
            i = self.index % 8 * 80
            block = self.base[:, i : i + 80] + self.rng.normal(0, 0.02e-6, (4, 80))
            self.index += 1
            fresh = self.send(block)
            assert fresh is not None
        return fresh

    def blink(self, monitor, *, wrong=False):
        for index in range(3):
            state = monitor.snapshot()
            assert state["phase"] == "blink" and state["slot"] == index + 1
            assert state["cue"] in (1, 2)
            slot = self.rng.normal(0, 4e-6, (4, 240))
            if not wrong:
                for center in (72, 175) if state["cue"] == 2 else (112,):
                    slot[:2] += 140e-6 * np.exp(-0.5 * ((np.arange(240) - center) / 10) ** 2)
            for section in np.split(slot, 3, axis=1):
                assert self.send(section) is False


@pytest.fixture
def source(monkeypatch):
    # Isolate wake policy from classification. The classifier has separate labelled tests.
    inlet = Inlet()
    monkeypatch.setattr(awake, "open_stream", inlet.open)
    monkeypatch.setattr(WakeModel, "gate", lambda *_: inlet.alertness)
    monitor = awake.LiveMonitor(clock=lambda: inlet.captured_at)
    try:
        yield monitor, inlet
    finally:
        monitor.stop()
        inlet.blocks.put(None)


def connect(monitor, inlet):
    assert monitor.start("test", consent=True)["phase"] == "connecting"
    assert inlet.ready.get(timeout=45) is True
    with pytest.raises(LiveError):
        monitor.enroll()
    inlet.rest(2)
    assert all(monitor.snapshot()["contact"].values())
    assert monitor.enroll()["phase"] == "enrolling"
    inlet.rest(120)


@contextmanager
def persistent_source(monkeypatch, store, *, day=0, profile=Inlet.profile):
    """New worker, clock and sensor. Repeated waveform plus independent synthetic noise."""
    inlet = Inlet()
    inlet.profile = profile
    inlet.captured_at += day * 86400
    inlet.rng = np.random.default_rng(700 + day)
    monkeypatch.setattr(awake, "open_stream", inlet.open)
    monkeypatch.setattr(WakeModel, "gate", lambda *_: inlet.alertness)
    monitor = awake.LiveMonitor(clock=lambda: inlet.captured_at, store=store)
    try:
        yield monitor, inlet
    finally:
        monitor.stop()
        inlet.blocks.put(None)


@pytest.fixture
def restored(monkeypatch):
    """Run the live worker with controlled embeddings and real signature verification."""
    seed = token_bytes(32)
    template, axis = np.eye(16)[:2]
    saved = SimpleNamespace(
        template=template.tolist(),
        binding="test",
        commitment=sign_digest(bytearray(seed), bytes(32)).commitment,
        sealed=b"",
        device=bytes(32),
        blocks=[],
    )
    control = SimpleNamespace(
        template=template, axis=axis, probe=0.8 * template + 0.6 * axis, valid=True
    )
    model = SimpleNamespace(embed=lambda _: control.probe, threshold=lambda _: 0.79)

    def sign(self, candidate, device, digest):
        np.testing.assert_array_equal(candidate, control.probe)
        return sign_digest(bytearray(seed), digest if control.valid else bytes(32))

    monkeypatch.setattr(awake, "warm_decoder", lambda: None)
    monkeypatch.setattr(awake, "binding", lambda _: "test")
    monkeypatch.setattr(awake.Encoder, "load", lambda: model)
    monkeypatch.setattr(awake.Credential, "sign", sign)
    monkeypatch.setattr(Saved, "read", lambda _: saved)
    with persistent_source(monkeypatch, object(), day=1) as (monitor, inlet):
        monitor.start("test", consent=True)
        assert inlet.ready.get(timeout=10) is True
        inlet.rest(120)
        assert monitor.snapshot()["phase"] == "enrolled"
        yield monitor, inlet, control


def _unlock(monitor, inlet):
    monitor.unlock()
    inlet.rest(40)
    assert monitor._review_reference is None
    inlet.blink(monitor)
    assert monitor.snapshot()["unlocked"]
    assert monitor._review_reference is not None


def test_review_reference_requires_a_verified_unlock_and_never_accumulates(restored):
    monitor, inlet, control = restored
    control.valid = False
    monitor.unlock()
    inlet.rest(40)
    inlet.blink(monitor)
    assert "Signature check failed" in monitor.snapshot()["reason"]
    assert monitor._review_reference is None and not monitor.snapshot()["unlocked"]
    control.valid = True
    monitor.unlock()
    inlet.rest(40)
    inlet.blink(monitor, wrong=True)
    assert monitor._review_reference is None and not monitor.snapshot()["unlocked"]

    for direction in (1, -1):
        control.probe = 0.8 * control.template + direction * 0.6 * control.axis
        _unlock(monitor, inlet)
        expected = 0.9 * control.template + 0.1 * control.probe
        expected /= np.linalg.norm(expected)
        np.testing.assert_allclose(monitor._review_reference, expected)
        np.testing.assert_array_equal(monitor._template, control.template)
        assert not monitor._template.flags.writeable
        digest = token_bytes(32)
        monitor.submit(digest)
        inlet.rest(40)
        inlet.blink(monitor)
        inlet.rest(4)
        np.testing.assert_allclose(monitor._review_reference, expected)
        monitor.consume(digest)
        assert monitor._review_reference is None
        with pytest.raises(LiveError):
            monitor.submit(digest)


@pytest.mark.parametrize("during_confirmation", [False, True])
def test_review_requires_both_identity_checks(restored, during_confirmation):
    monitor, inlet, control = restored
    _unlock(monitor, inlet)
    digest = token_bytes(32)
    monitor.submit(digest)
    if during_confirmation:
        inlet.rest(40)
        inlet.blink(monitor)
        assert monitor.snapshot()["verified"]
        # Only the extra reference would accept this direction.
        control.probe = 0.78 * control.template + np.sqrt(1 - 0.78**2) * control.axis
        assert control.probe @ monitor._review_reference > 0.79
        inlet.rest(4)
    else:
        # Only the original reference would accept this direction.
        control.probe = 0.8 * control.template - 0.6 * control.axis
        assert control.probe @ monitor._review_reference < 0.79
        inlet.rest(32)
    assert "Identity check failed" in monitor.snapshot()["reason"]
    assert monitor._review_reference is None
    with pytest.raises(LiveError):
        monitor.consume(digest)


def test_review_reference_ends_with_grant_proof_or_stream(restored):
    monitor, inlet, _ = restored
    _unlock(monitor, inlet)
    inlet.rest(120)
    assert not monitor.snapshot()["unlocked"] and monitor._review_reference is None
    _unlock(monitor, inlet)
    monitor.challenge()
    inlet.rest(40)
    inlet.blink(monitor)
    inlet.rest(120)
    assert not monitor.snapshot()["verified"] and monitor._review_reference is None
    _unlock(monitor, inlet)
    inlet.alertness = "drowsy"
    inlet.rest(4)
    assert not monitor.snapshot()["unlocked"] and monitor._review_reference is None
    inlet.alertness = "awake"
    inlet.rest(4)
    _unlock(monitor, inlet)
    monitor.challenge()
    inlet.captured_at += 1.25
    assert monitor.snapshot()["phase"] == "locked" and monitor._review_reference is None


@pytest.fixture
def enrollment(tmp_path, monkeypatch):
    """Save one real credential using a synthetic signal and a mocked wake decision."""
    keys = MemoryKeyStore()
    path = tmp_path / "private"

    def store():
        return SessionStore(path, keys)

    with persistent_source(monkeypatch, store()) as (monitor, inlet):
        assert not path.exists()
        with pytest.raises(LiveError):
            monitor.start("test", consent=False)
        assert not path.exists()
        monitor.start("test", consent=True)
        assert inlet.ready.get(timeout=45) is True
        inlet.rest(2)
        with pytest.raises(LiveError):
            monitor.enroll()
        monitor.enroll(save=True)
        inlet.rest(120)
        enrolled = monitor.snapshot()
        assert enrolled["persistent"] and enrolled["unlocked"]
        assert monitor._review_reference is None
        assert enrolled["unlockExpiresIn"] == 60
        commitment = enrolled["commitment"]
        assert commitment and enrolled["phase"] == "enrolled"
        replay = monitor._history[0].copy()
        saved = Saved.read(store())
        assert saved.commitment.hex() == commitment
        blob = next(path.glob("*.vault")).read_bytes()
        for data in (saved.device, saved.sealed, saved.commitment, replay.tobytes()):
            assert data not in blob
        with pytest.raises(LiveError):
            saved.write(store())
        inlet.rest(120)
        assert not monitor.snapshot()["unlocked"]
        assert monitor.stop()["commitment"] is None
    return store, commitment, replay


@pytest.mark.slow
def test_persistent_enrollment_separate_unlock_and_sign(enrollment, monkeypatch):
    store, commitment, _ = enrollment
    with persistent_source(monkeypatch, store(), day=1) as (monitor, inlet):
        monitor.start("test", consent=True)
        assert inlet.ready.get(timeout=10) is True
        state = monitor.snapshot()
        assert state["phase"] == "scanning" and state["commitment"] == commitment
        assert not state["unlocked"] and state["alertness"] == "unknown"
        inlet.rest(119)
        with pytest.raises(LiveError):
            monitor.enroll(save=True)
        with pytest.raises(LiveError):
            monitor.unlock()
        inlet.rest(1)
        assert monitor.snapshot()["phase"] == "enrolled"
        digest = token_bytes(32)
        with pytest.raises(LiveError):
            monitor.submit(digest)
        monitor.unlock()
        inlet.rest(40)
        inlet.blink(monitor, wrong=True)
        assert not monitor.snapshot()["unlocked"]
        monitor.unlock()
        inlet.rest(40)
        inlet.blink(monitor)
        state = monitor.snapshot()
        assert state["unlocked"] and not state["verified"]
        with pytest.raises(LiveError):
            monitor.consume(digest)
        inlet.alertness = "drowsy"
        inlet.rest(4)
        assert not monitor.snapshot()["unlocked"]
        with pytest.raises(LiveError):
            monitor.unlock()
        inlet.alertness = "awake"
        inlet.rest(4)
        monitor.unlock()
        inlet.rest(40)
        inlet.blink(monitor)
        assert monitor.submit(digest)["phase"] == "checking"
        inlet.rest(40)
        inlet.blink(monitor)
        assert monitor.snapshot()["verified"]
        proof = monitor.consume(digest)
        assert proof.commitment.hex() == commitment
        MLDSA44PublicKey.from_public_bytes(proof.public_key).verify(
            proof.signature, digest, CONTEXT
        )
        assert not monitor.snapshot()["unlocked"]
        with pytest.raises(LiveError):
            monitor.submit(token_bytes(32))
        with pytest.raises(LiveError):
            monitor.consume(digest)


@pytest.mark.slow
def test_restored_enrollment_refuses_replay_and_changed_montage(enrollment, monkeypatch):
    store, _, replay = enrollment
    with persistent_source(monkeypatch, store(), day=2) as (monitor, inlet):
        monitor.start("test", consent=True)
        assert inlet.ready.get(timeout=10) is True
        assert inlet.send(replay) is None
        assert monitor.snapshot()["phase"] == "locked"
        assert "Repeated" in monitor.snapshot()["reason"]

    with persistent_source(monkeypatch, store(), day=3, profile="AF7/AF8/T9/T10/256") as (
        monitor,
        inlet,
    ):
        monitor.start("test", consent=True)
        assert inlet.closed.wait(timeout=10)
        assert monitor.snapshot()["phase"] == "locked"
        assert monitor.snapshot()["commitment"] is None
        assert inlet.index == 0


@pytest.mark.slow
def test_restored_http_unlock_signature_and_erase(enrollment, monkeypatch, tmp_path):
    """An unlock never emits an Ada receipt. Erasure revokes an approved proof."""
    store, commitment, _ = enrollment
    journal = tmp_path / "local.md"
    headers = {"Origin": ORIGIN, "X-Noha-Session": "a" * 32}
    with (
        persistent_source(monkeypatch, store(), day=4) as (monitor, inlet),
        TestClient(create_app(monitor, journal), base_url=API, headers=headers) as client,
    ):

        def act(action, **fields):
            return client.post("/live", json={"action": action, **fields})

        act("connect", name="test", consent=True).raise_for_status()
        assert inlet.ready.get(timeout=10) is True
        inlet.rest(120)
        assert act("approve").status_code == 409
        assert not act("unlock").json()["pending"]
        inlet.rest(40)
        inlet.blink(monitor)
        assert act("status").json()["unlocked"]
        assert not journal.exists()
        assert act("approve").json()["proofId"] is None
        inlet.rest(40)
        inlet.blink(monitor)
        proof_id = act("status").json()["proofId"]
        assert len(proof_id) == 64
        receipt = act("confirm", proofId=proof_id).json()
        assert receipt["receipt"] == proof_id and receipt["commitment"] == commitment
        assert not receipt["unlocked"] and not receipt["pending"]
        assert act("confirm", proofId=proof_id).status_code == 409
        act("unlock").raise_for_status()
        inlet.rest(40)
        inlet.blink(monitor)
        act("approve").raise_for_status()
        inlet.rest(40)
        inlet.blink(monitor)
        second = act("status").json()["proofId"]
        assert second and second != proof_id
        assert act("confirm", proofId=proof_id).status_code == 409
        with pytest.raises(LiveError):
            erase(store(), "0" * 64)
        assert Saved.read(store()).commitment.hex() == commitment
        erase(store(), commitment)
        assert act("confirm", proofId=second).status_code == 409
        assert act("status").json()["phase"] == "locked"
    assert [row.split(" · ")[3] for row in journal.read_text().splitlines()] == [
        "requested",
        "verified",
        "requested",
        "refused",
    ]
    assert Saved.read(store()) is None


@pytest.mark.slow
def test_unrelated_synthetic_signal_cannot_unlock(enrollment, monkeypatch):
    store, _, _ = enrollment
    with persistent_source(monkeypatch, store(), day=5) as (monitor, inlet):
        t = np.arange(640) / 160
        inlet.base = inlet.rng.normal(0, 3e-6, (4, 640))
        inlet.base += 70e-6 * np.sin(2 * np.pi * np.array([9, 15, 27, 37])[:, None] * t)
        monitor.start("test", consent=True)
        assert inlet.ready.get(timeout=10) is True
        inlet.rest(120)
        monitor.unlock()
        inlet.rest(40)
        state = monitor.snapshot()
        assert state["phase"] == "enrolled" and "Identity check failed" in state["reason"]
        assert not state["unlocked"] and not state["verified"]
        with pytest.raises(LiveError):
            monitor.submit(token_bytes(32))


def test_invalid_saved_enrollment_cannot_fall_back_to_memory(tmp_path):
    keys = MemoryKeyStore()
    store = SessionStore(tmp_path / "private", keys)
    store.save(b'{"version":"unrecognized"}')
    with pytest.raises(LiveError, match="unavailable"):
        Saved.read(store)
    path = next((tmp_path / "private").glob("*.vault"))
    payload = path.read_bytes()
    path.write_bytes(payload[:-1] + bytes([payload[-1] ^ 1]))
    with pytest.raises(LiveError, match="unavailable"):
        Saved.read(store)


def test_consent_and_contact(source, monkeypatch):
    monitor, inlet = source
    monkeypatch.setattr(awake, "warm_decoder", lambda: None)
    for consent in (False, 1, None):
        with pytest.raises(LiveError):
            monitor.start("test", consent=consent)
    assert monitor.snapshot()["phase"] == "off"
    monitor.start("test", consent=True)
    assert inlet.ready.get(timeout=10) is True
    inlet.rest(2)
    monitor.enroll()
    assert inlet.send(np.zeros((4, 80))) is None
    state = monitor.snapshot()
    assert state["phase"] == "locked" and not state["enrolled"]
    assert not any(state["contact"].values()) and not state["verified"]


@pytest.mark.parametrize("label", ["unknown", "drowsy", "asleep"])
def test_nonwake_enrollment_is_refused(source, monkeypatch, label):
    monitor, inlet = source
    monkeypatch.setattr(awake, "warm_decoder", lambda: None)
    inlet.alertness = label
    connect(monitor, inlet)
    state = monitor.snapshot()
    assert state["phase"] == "scanning" and state["alertness"] == label
    assert not state["enrolled"] and state["commitment"] is None
    with pytest.raises(LiveError):
        monitor.challenge()


def test_repeated_or_stale_eeg_relocks(source, monkeypatch):
    monitor, inlet = source
    monkeypatch.setattr(awake, "warm_decoder", lambda: None)
    monitor.start("test", consent=True)
    assert inlet.ready.get(timeout=10) is True
    block = inlet.base[:, :80]
    assert inlet.send(block) is False
    assert inlet.send(block) is None
    assert monitor.snapshot()["phase"] == "locked"


def test_stalled_inlet_clears_the_session_before_the_read_returns(source, monkeypatch):
    monitor, inlet = source
    monkeypatch.setattr(awake, "warm_decoder", lambda: None)
    monitor.start("test", consent=True)
    assert inlet.ready.get(timeout=10) is True
    inlet.rest(2)
    monitor.enroll()
    inlet.captured_at += 1.25
    assert monitor.snapshot()["phase"] == "locked"
    assert inlet.send(inlet.base[:, :80]) is None
    assert monitor.snapshot()["phase"] == "locked"


def test_real_wake_gate_blocks_synthetic_noise(monkeypatch):
    inlet = Inlet()
    monitor = awake.LiveMonitor(clock=lambda: inlet.captured_at)
    monkeypatch.setattr(awake, "open_stream", inlet.open)
    monkeypatch.setattr(awake, "warm_decoder", lambda: None)
    try:
        connect(monitor, inlet)
        assert monitor.snapshot()["phase"] == "scanning"
        assert monitor.snapshot()["alertness"] == "unknown"
        with pytest.raises(LiveError):
            monitor.challenge()
    finally:
        monitor.stop()
        inlet.blocks.put(None)


@pytest.mark.slow
def test_local_proof_one_time_expiry_and_contact(source, monkeypatch):
    sign = awake.Credential.sign
    signed = []

    def track(credential, candidate, device, digest):
        signed.append(digest)
        return sign(credential, candidate, device, digest)

    monkeypatch.setattr(awake.Credential, "sign", track)
    monitor, inlet = source
    connect(monitor, inlet)
    enrollment = monitor.snapshot()
    assert enrollment["phase"] == "enrolled" and len(enrollment["commitment"]) == 64

    def approve():
        digest = token_bytes(32)
        assert monitor.submit(digest)["phase"] == "checking"
        assert inlet.rest(40) is True
        inlet.blink(monitor)
        state = monitor.snapshot()
        assert state["phase"] == "verified" and state["expiresIn"] == 60
        return digest

    digest = approve()
    assert not signed
    proof = monitor.consume(digest)
    assert signed == [digest]
    assert proof.commitment.hex() == enrollment["commitment"]
    MLDSA44PublicKey.from_public_bytes(proof.public_key).verify(
        proof.signature, digest, CONTEXT
    )
    assert monitor.snapshot()["phase"] == "enrolled"
    for operation in (monitor.submit, monitor.consume):
        with pytest.raises(LiveError):
            operation(digest)

    digest = approve()
    with pytest.raises(LiveError):
        monitor.consume(token_bytes(32))
    with pytest.raises(LiveError):
        monitor.consume(digest)

    digest = approve()
    inlet.rest(119)
    assert monitor.snapshot()["verified"]
    inlet.rest(1)
    assert not monitor.snapshot()["verified"]
    with pytest.raises(LiveError):
        monitor.consume(digest)

    digest = approve()
    assert inlet.send(None) is None
    state = monitor.snapshot()
    assert state["phase"] == "locked" and state["commitment"] is None
    assert len(signed) == 1
    with pytest.raises(LiveError):
        monitor.consume(digest)


@pytest.mark.slow
def test_blink_failure_cooldown_and_nonwake_cancel(source):
    monitor, inlet = source
    connect(monitor, inlet)
    for _ in range(3):
        monitor.challenge()
        inlet.rest(40)
        inlet.blink(monitor, wrong=True)
        assert monitor.snapshot()["phase"] == "enrolled"
    assert monitor.snapshot()["retryAfter"] == 30
    with pytest.raises(LiveError):
        monitor.challenge()
    inlet.rest(60)
    digest = token_bytes(32)
    monitor.submit(digest)
    inlet.rest(40)
    inlet.blink(monitor)
    assert monitor.snapshot()["verified"]
    inlet.alertness = "drowsy"
    inlet.rest(4)
    with pytest.raises(LiveError):
        monitor.consume(digest)
    assert monitor.snapshot()["alertness"] == "drowsy"
    assert not monitor.snapshot()["unlocked"]
    with pytest.raises(LiveError):
        monitor.challenge()
    inlet.alertness = "awake"
    inlet.rest(4)
    assert monitor.snapshot()["reason"] is None
    monitor.challenge()
    inlet.alertness = "unknown"
    inlet.rest(4)
    assert monitor.snapshot()["phase"] == "enrolled"
    assert not monitor.snapshot()["verified"]


def test_incomplete_or_out_of_distribution_samples_are_unknown():
    model = WakeModel.load()
    for value in (0, np.nan, np.inf):
        assert model.gate(np.full((4, 9600), value)) == "unknown"
    assert model.gate(np.empty((4, 0))) == "unknown"
    assert model.classify(np.ones((3, 4800))) == "unknown"
    noise = np.random.default_rng(55).normal(0, 10e-6, (4, 9600))
    assert model.gate(noise) == "unknown"
    assert np.allclose(
        features(noise[None, :, :4800], 160), features(2.5 * noise[None, :, :4800], 160)
    )


@pytest.mark.slow
def test_scored_sleep_edf_two_consecutive_window_rule():
    from noha.alertness import MODEL

    from data.sleep_cassette import RATE, load

    if not all((CACHE / name).is_file() for name in HASHES if name.startswith("SC4431")):
        pytest.skip("Run python -m data.sleep_cassette for scored records")
    model = WakeModel.load(MODEL)
    data, labels = load(43)
    predicted = np.concatenate(
        [model.predict(features(data[i : i + 64], RATE)) for i in range(0, len(labels), 64)]
    )
    allowed = (predicted[1:] == "awake") & (predicted[:-1] == "awake") & (labels[:-1] >= 0)
    assert np.any(allowed & (labels[1:] == 0))
    assert not np.any(allowed & (labels[1:] > 0))
    assert {"asleep", "drowsy", "unknown"} <= set(predicted)


def test_frozen_model_pins():
    import json

    from noha.alertness import MODEL

    from data.sleep_cassette import MANIFEST

    metrics = json.loads((MODEL.parents[1] / "metrics" / MODEL.name).read_text())
    assert metrics["model_sha256"] == sha256(MODEL.read_bytes()).hexdigest()
    assert metrics["manifest_sha256"] == sha256(MANIFEST.read_bytes()).hexdigest()
    seen = set()
    for name in ("train", "calibration", "evaluation", "confirmation"):
        assert not seen.intersection(metrics[name]["subjects"])
        seen.update(metrics[name]["subjects"])
    assert len(seen) == 40


@pytest.mark.slow
def test_live_model_on_a_scored_wake_pair(monkeypatch):
    """Exercise enrollment plumbing on a calibration fixture, outside the reported trials."""
    from data import boas
    from ml.train.headband_alertness import quality

    if not all(
        (boas.CACHE / name).is_file() for name in boas.HASHES if name.startswith("sub-8_")
    ):
        pytest.skip("Run python -m data.boas for the optional wearable fixture")
    frontal, labels = boas.load(8)
    model = WakeModel.load()
    valid = (labels == 0) & quality(frontal)
    # The public headband has frontal channels only. Supply synthetic temporal noise to
    # exercise the four-channel adapter. No person-level performance is inferred.
    inlet = Inlet()
    for i in np.flatnonzero(valid[:-1] & valid[1:]):
        window = np.vstack(
            (
                np.concatenate(frontal[i : i + 2], axis=1),
                inlet.rng.normal(0, 10e-6, (2, 9600)),
            )
        )
        if model.gate(window) == "awake":
            break
    else:
        pytest.fail("Expected a calibration wake pair")
    monitor = awake.LiveMonitor(clock=lambda: inlet.captured_at)
    monkeypatch.setattr(awake, "open_stream", inlet.open)
    try:
        monitor.start("test", consent=True)
        assert inlet.ready.get(timeout=45) is True
        inlet.rest(2)
        monitor.enroll()
        for block in np.split(window, 120, axis=1):
            assert inlet.send(block) is False
        assert monitor.snapshot()["phase"] == "enrolled"
        assert monitor.snapshot()["alertness"] == "awake"
    finally:
        monitor.stop()
        inlet.blocks.put(None)


def test_headband_model_pins():
    import json

    from noha.alertness import WEARABLE

    from data import boas

    metrics = json.loads((WEARABLE.parents[1] / "metrics" / WEARABLE.name).read_text())
    assert metrics["model_sha256"] == sha256(WEARABLE.read_bytes()).hexdigest()
    assert metrics["manifest_sha256"] == sha256(boas.MANIFEST.read_bytes()).hexdigest()
    for key, group in zip(
        ("train", "calibration", "evaluation"),
        (boas.TRAIN, boas.CALIBRATE, boas.EVALUATE),
        strict=True,
    ):
        assert metrics[key]["subjects"] == sorted(group)


@pytest.mark.parametrize("label", ["unknown", "drowsy", "asleep"])
def test_wake_loss_during_blink_cancels_the_saved_unlock(restored, label, monkeypatch):
    monitor, inlet, _ = restored
    monitor.unlock()
    inlet.rest(40)
    assert monitor.snapshot()["phase"] == "blink"
    # Keep eight valid half-second blocks so this exercises the final cue boundary.
    inlet.rest(8)
    assert monitor.snapshot()["slot"] == 3
    inlet.alertness = label
    monkeypatch.setattr(awake, "detect", lambda *_: pytest.fail("Stale wake reached blink"))
    inlet.rest(1)
    state = monitor.snapshot()
    assert state["phase"] == "enrolled" and state["alertness"] == label
    assert not state["verified"] and not state["unlocked"]
    assert state["cue"] is None and monitor._review_reference is None
    assert not monitor._digest
    with pytest.raises(LiveError):
        monitor.unlock()


def test_wake_screen_tracks_cue_and_every_pending_confirmation_block(restored, monkeypatch):
    monitor, inlet, _ = restored
    _unlock(monitor, inlet)
    digest = token_bytes(32)
    monitor.submit(digest)
    inlet.rest(40)
    history = []

    def screen(_, window):
        history.append(window)
        return inlet.alertness

    monkeypatch.setattr(WakeModel, "gate", screen)
    inlet.blink(monitor)
    assert monitor.snapshot()["verified"] and len(history) == 9
    # The latest awake window includes the actual blink blocks in order.
    for first, second in pairwise(history):
        np.testing.assert_array_equal(first[:, 80:], second[:, :-80])
    assert np.max(history[-1][:2, -720:]) > 100e-6
    inlet.alertness = "unknown"
    inlet.rest(1)
    assert len(history) == 10 and not monitor.snapshot()["verified"]
    np.testing.assert_array_equal(history[-2][:, 80:], history[-1][:, :-80])
    with pytest.raises(LiveError):
        monitor.consume(digest)


def test_wake_rejects_quality_failures_even_with_confident_predictions(monkeypatch):
    model = WakeModel.load()
    monkeypatch.setattr(WakeModel, "predict", lambda *_: ["awake"])
    source = np.random.default_rng(15).normal(0, 5e-6, (4, 9600))
    assert model.gate(source) == "awake"
    # Common sensor faults can survive per-epoch power normalization.
    signal = source.copy()
    signal[1] = 10e-6 - 1.3 * signal[0]
    assert model.gate(signal) == "unknown"
    signal = source.copy()
    signal[0, 4800:] *= 10
    assert model.gate(signal) == "unknown"
    signal = source.copy()
    signal[2, 4799:4801] = (200e-6, -200e-6)
    assert model.gate(signal) == "unknown"
    signal = source.copy()
    signal[0, 4790:4810] = 0
    assert model.gate(signal) == "unknown"
    assert model.gate(source[:, :4800]) == "unknown"
