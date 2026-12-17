"""Cross-day source isolation, signal handling and local file import."""

import json
import os
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes

import numpy as np
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from noha import recordings, replay
from noha.encoder import Matrix
from noha.recordings import Recordings, RecordingsError, load_joint
from noha.vault.gate import Credential, UnlockError
from noha.vault.signing import CONTEXT

from data import visits
from ml.train.export_joint import coefficients
from scripts.prepare_recordings import _signal, prepare


@pytest.fixture(autouse=True)
def isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NOHA_RECORDINGS", raising=False)

    def offline(*_: object, **__: object) -> None:
        pytest.fail("Test attempted a download")

    monkeypatch.setattr(visits, "fetch", offline)


def test_joint_artifact_is_frozen_and_has_no_individual_templates(tmp_path: Path) -> None:
    model = load_joint()
    assert model is load_joint()
    weights = coefficients(model)
    bundle = json.loads(recordings.MODEL.read_text())
    assert set(bundle) == {"version", "source", "coefficients"}
    assert bundle["version"] == "noha-joint-v1"
    assert set(bundle["coefficients"]) == set(weights)
    assert len(weights) == 24
    assert all(not values.flags.writeable for values in weights.values())
    path = tmp_path / "modified.json"
    bundle["coefficients"]["paired.spatial.scale"][0] += 1
    path.write_text(json.dumps(bundle))
    with pytest.raises(RecordingsError, match="pinned"):
        load_joint(path)


def _waves() -> Matrix:
    # Controlled, distinct perturbations exercise the real decoder without personal data.
    rng = np.random.default_rng(291)
    original = rng.normal(scale=8e-6, size=(2, 4, 9600))
    return original + rng.normal(scale=1e-8, size=(4, 2, 4, 9600))


def test_route_by_visit_and_reopen_without_a_template(monkeypatch: pytest.MonkeyPatch) -> None:
    waves = _waves()
    seen = []

    def read(subject: int, session: int, minute: int = 1, *, closed: bool) -> Matrix:
        seen.append((subject, session, minute, closed))
        index = session - 1 if session < 3 else minute - 2
        return waves[index, int(closed)]

    monkeypatch.setattr(visits, "load", read)
    monkeypatch.setattr(visits, "repeat", read)
    source = Recordings()
    assert source.summaries == [] and not source.local
    device = token_bytes(32)
    enrolled = source.enroll(46, device)
    assert enrolled.day_profile(device).cutoff == recordings.WEIGHTED_CUTOFF
    assert sorted(seen) == [
        (46, session, minute, eye)
        for session in (1, 2)
        for minute in (1, 2)
        for eye in (False, True)
    ]
    assert len(source.summaries) == 476
    assert source.summaries[0] == replay.summarize(waves[0, 0, :, :320])
    assert source.summaries[119] == replay.summarize(waves[0, 1, :, :320])
    # No enrollment data or identity score needs to survive the process boundary.
    source = Recordings()
    reopened = Credential(enrolled.commitment, enrolled.sealed)
    for minute in (4, 5):
        seen.clear()
        digest = token_bytes(32)
        proof = source.sign(reopened, device, 46, minute, digest)
        assert proof.commitment == enrolled.commitment
        assert sorted(seen) == [(46, 3, minute, eye) for eye in (False, True)]
        assert len(source.summaries) == 118
        assert source.summaries[0] == replay.summarize(waves[minute - 2, 0, :, :320])
        verifier = MLDSA44PublicKey.from_public_bytes(proof.public_key)
        verifier.verify(proof.signature, digest, CONTEXT)
        with pytest.raises(InvalidSignature):
            verifier.verify(proof.signature, token_bytes(32), CONTEXT)

    with pytest.raises(UnlockError):
        source.sign(reopened, token_bytes(32), 46, 5, token_bytes(32))
    assert not source.summaries
    new_device = token_bytes(32)
    reissued = source.reissue(reopened, device, 46, 4, new_device)
    assert reissued.commitment == reopened.commitment
    assert reissued.sealed != reopened.sealed
    source.sign(reissued, new_device, 46, 5, token_bytes(32))
    with pytest.raises(UnlockError):
        source.sign(reissued, device, 46, 5, token_bytes(32))


@pytest.mark.parametrize("person", [0, 1, 32, 44, 61, True, 46.0])
def test_only_available_sources(person: int) -> None:
    with pytest.raises(RecordingsError, match="source"):
        Recordings().enroll(person, token_bytes(32))


@pytest.mark.parametrize("minute", [True, 0, 2.0, 6])
def test_only_available_minutes(minute: int) -> None:
    with pytest.raises(RecordingsError, match="return"):
        Recordings().sign(Credential(b"", b""), bytes(32), 46, minute, bytes(32))


def test_data_unavailable_and_unusable_are_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    source = Recordings()

    def broken(*_: object, **__: object) -> None:
        raise OSError("/home/private/sub-46/metadata")

    monkeypatch.setattr(visits, "load", broken)
    with pytest.raises(RecordingsError, match="OpenNeuro") as failed:
        source.enroll(46, bytes(32))
    assert "private" not in str(failed.value)
    monkeypatch.setattr(visits, "load", lambda *_, **__: np.zeros((4, 9600)))
    monkeypatch.setattr(visits, "repeat", visits.load)
    with pytest.raises(RecordingsError, match="usable"):
        source.enroll(46, bytes(32))
    assert not source.summaries


def _paths(tmp_path: Path) -> tuple[list[str], list[str]]:
    dates = ["2026-10-10", "2026-11-12"]
    files = [
        (str(tmp_path / f"{day}-{kind}.csv")) for day in dates for kind in ("open", "closed")
    ]
    return [dates[0], *files[:2]], [dates[1], *files[2:]]


def test_import_csv_and_sign_locally(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    first, later = _paths(tmp_path)
    output = tmp_path.resolve() / "private"
    waves = _waves().reshape(2, 2, 2, 4, 9600)
    for day, visit in enumerate([first, later]):
        for condition, path in enumerate(visit[1:]):
            values = waves[day, :, condition].transpose(0, 2, 1).reshape(-1, 4)
            np.savetxt(
                path, values * 1e6, delimiter=",", header="AF7,AF8,TP9,TP10", comments=""
            )
    with pytest.raises(ValueError, match="later date"):
        prepare(output, first, first, 160, "uV")
    with pytest.raises(ValueError, match="csv-rate"):
        prepare(output, first, later, None, "uV")
    with pytest.raises(RecordingsError, match="non-overlapping"):
        prepare(output, first, [later[0], *first[1:]], 160, "uV")
    prepare(output, first, later, 160, "uV")
    assert output.stat().st_mode & 0o777 == 0o700
    assert all(f.stat().st_mode & 0o777 == 0o600 for f in output.iterdir())
    monkeypatch.setenv("NOHA_RECORDINGS", str(output))
    source = Recordings()
    assert source.local
    with pytest.raises(RecordingsError, match="source"):
        source.enroll(46, bytes(32))
    key = token_bytes(32)
    preview = source.preview(0)
    assert (preview.required, preview.total) == (10, 15)
    credential = source.enroll(0, key)
    assert credential.day_profile(key).cutoff == recordings.EXTERNAL_CUTOFF
    with pytest.raises(RecordingsError, match="return"):
        source.sign(credential, key, 0, 1, bytes(32))
    for minute in (4, 5):
        proof = source.sign(credential, key, 0, minute, token_bytes(32))
        assert proof.commitment == credential.commitment
    manifest = output / "manifest.json"
    manifest.write_text(manifest.read_text().replace("2026-11-12", "2026-11-13"))
    with pytest.raises(RecordingsError, match="local visit"):
        source.sign(credential, key, 0, 5, token_bytes(32))
    assert not source.summaries


def test_fif_selects_channels_and_resamples_each_minute(tmp_path: Path) -> None:
    import mne
    from scipy.signal import resample_poly

    rng = np.random.default_rng(86)
    # Shuffle the cap order, include an unrelated channel and keep native units in volts.
    names = ["TP10", "Fp1", "EEG_AF7", "TP9", "AF8"]
    values = rng.normal(scale=1e-5, size=(5, 120 * 256))
    info = mne.create_info(names, sfreq=256, ch_types="eeg")
    raw = mne.io.RawArray(values, info, verbose=False)
    path = tmp_path / "first_raw.fif"
    raw.save(path, fmt="double", verbose=False)
    result = _signal(path, None, None)
    assert result.shape == (2, 4, 9600)
    for minute, block in enumerate(np.split(values[[2, 4, 3, 0]], 2, axis=1)):
        expected = resample_poly(block, 160, 256, axis=-1)
        np.testing.assert_allclose(result[minute], expected, atol=1e-10)
    raw.info["bads"] = ["TP10"]
    other = tmp_path / "bad_raw.fif"
    raw.save(other, verbose=False)
    with pytest.raises(ValueError, match="marked as bad"):
        _signal(other, None, None)


@pytest.fixture
def private(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    output = tmp_path.resolve() / "visits"
    output.mkdir(mode=0o700)
    manifest = {
        "format": "noha-visits-f32le-v1",
        "rateHz": 160,
        "units": "V",
        "channels": visits.CHANNELS,
    }
    for day, name in enumerate(("enrollment", "later")):
        data = _waves()[day * 2 : day * 2 + 2].astype("<f4").tobytes()
        (output / f"{name}.f32").write_bytes(data)
        manifest[name] = {"day": f"2026-10-{10 + day}", "sha256": sha256(data).hexdigest()}
    (output / "manifest.json").write_text(json.dumps(manifest))
    for path in output.iterdir():
        path.chmod(0o600)
    monkeypatch.setenv("NOHA_RECORDINGS", str(output))
    return output


@pytest.mark.parametrize(
    "invalid", ["wide", "permissions", "symlink", "hardlink", "hash", "unit", "date", "shifted"]
)
def test_refuse_private_source_misconfiguration(private: Path, invalid: str) -> None:
    manifest = private / "manifest.json"
    later = private / "later.f32"
    match = "local visit"
    if invalid == "wide":
        private.chmod(0o755)
    elif invalid == "permissions":
        manifest.chmod(0o644)
    elif invalid == "symlink":
        manifest.rename(private / "copy")
        manifest.symlink_to(private / "copy")
    elif invalid == "hardlink":
        os.link(later, private / "copy")
    elif invalid == "hash":
        later.write_bytes(bytes(later.stat().st_size))
    elif invalid == "unit":
        manifest.write_text(manifest.read_text().replace('"V"', '"uV"'))
    elif invalid == "date":
        manifest.write_text(manifest.read_text().replace("2026-10-11", "2026-10-10"))
    elif invalid == "shifted":
        values = _waves()
        values[3, 1, :, 321:] = values[0, 0, :, :-321]
        data = values[2:].astype("<f4").tobytes()
        later.write_bytes(data)
        meta = json.loads(manifest.read_text())
        meta["later"]["sha256"] = sha256(data).hexdigest()
        manifest.write_text(json.dumps(meta))
        match = "non-overlapping"
    with pytest.raises(RecordingsError, match=match):
        Recordings().sign(Credential(b"", b""), bytes(32), 0, 4, bytes(32))


@pytest.mark.slow
def test_public_visit_recovery_from_cache() -> None:
    for person, session, suffix in [
        (46, 1, ""),
        (46, 2, ""),
        (46, 1, ".m2"),
        (46, 2, ".m2"),
        (46, 3, ".m4"),
        (46, 3, ".m5"),
        (45, 3, ".m4"),
    ]:
        sub = f"sub-{person:02d}"
        for condition in ("open", "closed"):
            name = f"{sub}_ses-session{session}_task-eyes{condition}_"
            if not all(
                (visits.CACHE / (name + end)).is_file()
                for end in ("channels.tsv", "eeg.eeg" + suffix)
            ):
                pytest.skip("Run make eval-weighted to populate the public visit cache.")
    source = Recordings()
    key = token_bytes(32)
    credential = source.enroll(46, key)
    for minute in (4, 5):
        proof = source.sign(credential, key, 46, minute, token_bytes(32))
        assert proof.commitment == credential.commitment
    with pytest.raises(UnlockError):
        source.sign(credential, key, 45, 4, token_bytes(32))
    assert not source.summaries


def test_v2_refuses_short_enrollment_or_epoch_reuse(private: Path) -> None:
    manifest = private / "manifest.json"
    meta = json.loads(manifest.read_text())
    meta["format"] = "noha-visits-f32le-v2"
    manifest.write_text(json.dumps(meta))
    with pytest.raises(RecordingsError, match="local visit"):
        Recordings().preview(0)
    base = _waves()
    two = np.concatenate([base[:2], base[2:]], axis=-1)
    two[1, 1, :, -640:] = two[0, 1, :, :640]
    payload = two.astype("<f4").tobytes()
    (private / "enrollment.f32").write_bytes(payload)
    meta["enrollment"]["sha256"] = sha256(payload).hexdigest()
    manifest.write_text(json.dumps(meta))
    with pytest.raises(RecordingsError, match="non-overlapping"):
        Recordings().preview(0)
