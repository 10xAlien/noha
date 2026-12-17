"""The sealed profile determines exactly one encoder through restore and reissue."""

import json
from pathlib import Path
from secrets import token_bytes

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
from noha import recordings
from noha.crossday import reading
from noha.mixed import CUTOFF, DIMENSIONS
from noha.recordings import MIXED_MODEL, Recordings, RecordingsError, load_joint, load_mixed
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential, UnlockError

from ml.eval.sealed import DEMO_CUTOFF
from ml.train.export_mixed import coefficients


def test_pinned_weights_contain_only_shared_transforms(tmp_path: Path) -> None:
    model = load_mixed()
    assert model is load_mixed()
    assert model.high_resolution.base is load_joint()
    bundle = json.loads(MIXED_MODEL.read_text())
    assert set(bundle) == {"version", "base", "source", "coefficients"}
    assert bundle["version"] == "noha-mixed-v1"
    assert bundle["base"] == "noha-joint-v1"
    weights = coefficients(model)
    assert set(weights) == set(bundle["coefficients"])
    assert len(weights) == 32
    assert all(not block.flags.writeable for block in weights.values())
    altered = tmp_path / "changed.json"
    bundle["coefficients"]["lag.paired.scale"][0] *= 1.1
    altered.write_text(json.dumps(bundle))
    with pytest.raises(RecordingsError, match="pinned"):
        load_mixed(altered)


def test_mixed_embedding_has_fixed_weights_and_requires_clean_signal() -> None:
    pair = np.random.default_rng(3).normal(scale=7e-6, size=(2, 4, 9600))
    model = load_mixed()
    vector = reading(model, pair)
    assert vector.shape == (DIMENSIONS,) and np.linalg.norm(vector) == pytest.approx(1.0)
    start = 0
    for size, weight in ((291, 0.50), (144, 0.20), (144, 0.10), (480, 0.10), (288, 0.10)):
        assert np.sum(vector[start : start + size] ** 2) == pytest.approx(weight)
        start += size
    assert start == DIMENSIONS
    pair[0, 1, : 5 * 640] = 0
    np.testing.assert_allclose(reading(model, pair), model.embed(pair[..., 5 * 640 :]))
    pair[1, 3, -640:] = 0
    with pytest.raises(ValueError, match="usable"):
        reading(model, pair)


@pytest.mark.parametrize("prior", [False, True])
def test_original_profile_survives_restore_and_reissue(monkeypatch, prior: bool) -> None:
    rng = np.random.default_rng(237)
    base = rng.normal(scale=1e-5, size=(2, 4, 9600))
    data = base + rng.normal(scale=1e-8, size=(4, 2, 4, 9600))
    source = Recordings()

    def first(person, *, extended):
        assert not extended
        return data[:2]

    monkeypatch.setattr(source, "_first", first)
    monkeypatch.setattr(source, "_later", lambda _, minute: data[minute - 2])
    device = token_bytes(32)
    if prior:
        enrolled = Credential.enroll(
            np.stack([reading(load_joint(), pair) for pair in data[:2]]),
            device,
            profile=DayProfile(DEMO_CUTOFF),
        )
        monkeypatch.setattr(recordings, "load_mixed", lambda: pytest.fail("Replaced joint"))
    else:
        enrolled = Credential.enroll(
            np.stack([reading(load_mixed(), pair) for pair in data[:2]]),
            device,
            profile=DayProfile(CUTOFF),
        )
        monkeypatch.setattr(recordings, "load_joint", lambda: pytest.fail("Fallback to joint"))
    profile = DayProfile(DEMO_CUTOFF if prior else CUTOFF)
    assert enrolled.day_profile(device) == profile
    with pytest.raises(UnlockError):
        enrolled.day_profile(token_bytes(32))
    recovery = MLKEM768PrivateKey.generate()
    backup = enrolled.backup(device, recovery.public_key())
    new = token_bytes(32)
    restored = Credential.restore(backup, recovery, enrolled.commitment, new)
    assert restored.day_profile(new) == profile
    assert source.sign(restored, new, 46, 4, token_bytes(32)).commitment == enrolled.commitment
    fresh = token_bytes(32)
    renewed = source.reissue(restored, new, 46, 4, fresh)
    assert renewed.day_profile(fresh) == profile
    assert source.sign(renewed, fresh, 46, 5, token_bytes(32)).commitment == enrolled.commitment


def test_unknown_profile_never_runs_an_encoder(monkeypatch) -> None:
    sessions = np.random.default_rng(29).normal(size=(2, 50))
    device = token_bytes(32)
    item = Credential.enroll(sessions, device, profile=DayProfile(0.9))
    monkeypatch.setattr(recordings, "load_joint", lambda: pytest.fail("Unexpected joint"))
    monkeypatch.setattr(recordings, "load_mixed", lambda: pytest.fail("Unexpected mixed"))
    with pytest.raises(UnlockError):
        recordings._model(item, device)
