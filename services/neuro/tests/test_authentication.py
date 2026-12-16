"""Engine integration. Synthetic stream tests carry no human performance claim."""

from secrets import token_bytes
from time import monotonic

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from noha import authentication as auth
from noha import trial
from noha.live import LiveError
from noha.matching import matches, usable
from noha.presence import PresenceMachine
from noha.vault.signing import CONTEXT
from pydantic import ValidationError

from data.eegmmidb import CACHE
from scripts.eeg_signer import Request


def test_consent_precedes_discovery(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("builtins.input", lambda _: "")
    monkeypatch.setattr(trial, "open_stream", lambda _: pytest.fail("No consent"))
    with pytest.raises(SystemExit, match="Cancelled"):
        trial.live_trial()


def test_quality_and_repeated_blocks():
    x = np.random.default_rng(1).normal(0, 10e-6, (4, 3200))
    assert usable(x)
    assert not usable(x[:3])
    assert not usable(x[:, :12])
    with pytest.raises(auth.Denied):
        auth._fingerprints(np.tile(x, (1, 2)))
    for value in (np.nan, np.inf, 0, 1e-3):
        y = x.copy()
        y[3, 17:95] = value
        assert not usable(y)
    assert not matches(auth.Encoder.load(), np.ones(16), x[:, 1:])


def test_bound_request():
    payer = "GABAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEJXA"
    wallet = "CAAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQC526"
    digest = "8ff1775a5f9901ea840083584e8142546894db99723a923b8babad8d06d3c30f"
    req = Request(
        payer=payer,
        wallet=wallet,
        digest=digest,
        rule=1,
        nonce="-1234567890123456789",
        expires=6287351,
        ledger=6287339,
    )
    assert req.checked(payer, wallet, 1) == bytes.fromhex(digest)
    for args in [(payer, wallet, 0), (payer, "other", 1), ("other", wallet, 1)]:
        with pytest.raises(auth.Denied):
            req.checked(*args)
    for update in [{"nonce": "1"}, {"ledger": 1}, {"expires": 1}, {"digest": "00" * 32}]:
        with pytest.raises(auth.Denied):
            req.model_copy(update=update).checked(payer, wallet, 1)
    for update in [{"nonce": 1}, {"rule": True}, {"amount": "20"}, {"nonce": "-0"}]:
        with pytest.raises(ValidationError):
            Request.model_validate({**req.model_dump(), **update})


class SyntheticStream:
    """No sensor access. A repeated spectrum with independent noise and fixed test blinks."""

    def __init__(self):
        self.rng = np.random.default_rng(41)
        self.base = self.rng.normal(0, 10e-6, (4, 640))
        self.pos = 0
        self.cue = 0
        self.interrupt = False
        self.captured_at = 0.0

    def read(self, seconds, *, fresh=True):
        self.captured_at = monotonic()
        if seconds == 1.5:
            if self.interrupt:
                raise LiveError("Removed")
            assert fresh == (self.cue == 0)
            slot = self.rng.normal(0, 4e-6, (4, 240))
            for center in (72, 175) if self.cue == 1 else (112,):
                slot[:2] += 140e-6 * np.exp(-0.5 * ((np.arange(240) - center) / 10) ** 2)
            self.cue += 1
            return slot
        width = int(seconds * 160)
        data = self.base[:, np.arange(self.pos, self.pos + width) % 640]
        self.pos += width
        return data + self.rng.normal(0, 0.02e-6, data.shape)


@pytest.mark.slow
def test_isolated_sensor_path(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        auth,
        "PresenceMachine",
        lambda mode: PresenceMachine(mode, entropy=lambda n: bytes(range(n))),
    )
    monkeypatch.setattr(
        auth, "load_replay", lambda **_: pytest.fail("No public replay in live mode")
    )
    source = SyntheticStream()
    experiment = auth.Experiment(source)
    digest = token_bytes(32)
    signed = experiment.approve(digest)
    assert source.cue == 3 and signed.commitment == experiment.commitment
    MLDSA44PublicKey.from_public_bytes(signed.public_key).verify(
        signed.signature, digest, CONTEXT
    )
    assert experiment._machine.snapshot().state == "LOCKED"
    with pytest.raises(auth.Denied):
        experiment.approve(digest)
    with pytest.raises(auth.Denied):
        experiment.approve(token_bytes(32), replay=object())
    source.interrupt = True
    with pytest.raises(LiveError, match="Removed"):
        experiment.approve(token_bytes(32))
    assert experiment._machine.snapshot().state == "LOCKED"


@pytest.mark.slow
def test_disjoint_public_authentication(capsys):
    if not all(
        (CACHE / f"{stem}_raw.fif").exists()
        for stem in ("S001R01", "S001R02", "S001R03", "S002R02")
    ):
        pytest.skip("Run make auth-data for the optional public trial")
    trial.replay_trial()
    output = capsys.readouterr().out
    assert output.count("DENIED") == 3
    assert output.count("signature verified") == 2
    assert "simulated" in output
