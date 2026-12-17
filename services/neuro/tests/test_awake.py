"""Local state and signature tests. Synthetic sources never enter the real LSL adapter."""

from contextlib import contextmanager
from hashlib import sha256
from queue import Queue
from secrets import token_bytes
from threading import Event

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from noha import awake
from noha.alertness import WakeModel, features
from noha.live import LiveError
from noha.vault.signing import CONTEXT

from data.sleep_cassette import CACHE, HASHES


class Inlet:
    """Deterministic half-second samples. Advance the acquisition thread only on request."""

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
    with pytest.raises(LiveError):
        monitor.challenge()
    inlet.alertness = "awake"
    inlet.rest(4)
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
