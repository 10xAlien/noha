"""Local EEG file layouts, disjoint session checks and importer privacy."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
from noha.recordings import Recordings, RecordingsError

from data.visits import CHANNELS
from scripts import prepare_recordings as importer


def _csv(path: Path, values: np.ndarray) -> str:
    np.savetxt(path, values.T, fmt="%d", delimiter=",", header=",".join(CHANNELS), comments="")
    return str(path)


@pytest.fixture(scope="module")
def sessions(tmp_path_factory: pytest.TempPathFactory) -> tuple[list[list[str]], np.ndarray]:
    directory = tmp_path_factory.mktemp("synthetic_sessions")
    # Integer microvolts give a byte-exact reference after conversion to float32 volts.
    rng = np.random.default_rng(407)
    signals = rng.integers(-20, 21, (4, 2, 4, 19200))
    pairs = [
        [_csv(directory / f"{i}-{j}.csv", data) for j, data in enumerate(session)]
        for i, session in enumerate(signals)
    ]
    return pairs, signals


@pytest.mark.parametrize("extended", [False, True])
@pytest.mark.parametrize("separate", [False, True])
def test_cli_preserves_session_condition_and_channel_order(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    sessions: tuple[list[list[str]], np.ndarray],
    extended: bool,
    separate: bool,
) -> None:
    pairs, signals = sessions
    output = tmp_path / "visits"
    args = [
        "prepare_recordings",
        "--enroll",
        "2026-01-01",
        *pairs[0],
        "--later",
        "2026-01-02",
        *pairs[2],
        "--csv-rate",
        "160",
        "--csv-units",
        "uV",
        "--output",
        str(output),
    ]
    if extended:
        args.extend(["--enroll-second", *pairs[1]])
    if separate:
        args.extend(["--later-second", *pairs[3]])
    monkeypatch.setattr(sys, "argv", args)
    importer.main()
    assert output.stat().st_mode & 0o777 == 0o700
    assert {f.name for f in output.iterdir()} == {
        "manifest.json",
        "enrollment.f32",
        "later.f32",
    }
    assert all(f.stat().st_mode & 0o777 == 0o600 for f in output.iterdir())

    def split(data: np.ndarray) -> np.ndarray:
        return np.stack(np.split(data, 2, axis=-1))

    enrollment = signals[:2] if extended else split(signals[0])
    returning = signals[2:, :, :, :9600] if separate else split(signals[2])
    expected = {
        "format": f"noha-visits-f32le-v{2 if extended else 1}",
        "units": "V",
        "channels": CHANNELS,
        "rateHz": 160,
    }
    for key, day, values in (
        ("enrollment", "2026-01-01", enrollment),
        ("later", "2026-01-02", returning),
    ):
        payload = (values * 1e-6).astype("<f4").tobytes()
        assert (output / f"{key}.f32").read_bytes() == payload
        expected[key] = {"day": day, "sha256": sha256(payload).hexdigest()}
    assert (output / "manifest.json").read_bytes() == json.dumps(expected).encode()


def test_import_rejects_repeated_sessions_and_cross_visit_overlap(
    sessions: tuple[list[list[str]], np.ndarray], tmp_path: Path
) -> None:
    pairs, signals = sessions
    output = tmp_path / "visits"
    first, later = ["2026-01-01", *pairs[0]], ["2026-01-02", *pairs[2]]
    # Reuse a four-second block from minute two of the second enrollment session.
    mixed = signals[3, 1].copy()
    mixed[:, 640:1280] = signals[1, 0, :, -640:]
    overlap = _csv(tmp_path / "overlap.csv", mixed)
    for extra, returning in (
        (pairs[0], None),
        (pairs[1], pairs[2]),
        (pairs[1], [pairs[3][0], overlap]),
    ):
        with pytest.raises(RecordingsError, match="non-overlapping"):
            importer.prepare(
                output, first, later, 160, "uV", enroll_second=extra, later_second=returning
            )
        assert not output.exists()


def test_incomplete_pairs_and_short_files_never_write_a_manifest(
    sessions: tuple[list[list[str]], np.ndarray], tmp_path: Path
) -> None:
    pairs, signals = sessions
    output = tmp_path / "visits"
    first, later = ["2026-01-01", *pairs[0]], ["2026-01-02", *pairs[2]]
    short = _csv(tmp_path / "short.csv", signals[1, 0, :, :9599])
    one_minute = _csv(tmp_path / "minute.csv", signals[1, 0, :, :9600])
    for extra, returning, reason in (
        ([], None, "eyes-open"),
        (None, pairs[3][:1], "eyes-open"),
        ([one_minute, pairs[1][1]], None, "120 seconds"),
        (None, [short, pairs[3][1]], "60 seconds"),
    ):
        with pytest.raises(ValueError, match=reason):
            importer.prepare(
                output, first, later, 160, "uV", enroll_second=extra, later_second=returning
            )
        assert not output.exists()


def test_one_minute_fif_reads_only_the_requested_samples(tmp_path: Path) -> None:
    import mne
    from scipy.signal import resample_poly

    rng = np.random.default_rng(11)
    data = rng.normal(scale=1e-5, size=(4, 256 * 70))
    raw = mne.io.RawArray(data, mne.create_info(list(CHANNELS), 256, "eeg"), verbose=False)
    raw.set_annotations(mne.Annotations([62], [2], ["BAD"]))
    path = tmp_path / "later_raw.fif"
    raw.save(path, fmt="double", verbose=False)
    short = importer._signal(path, None, None, minutes=1)
    assert short.shape == (1, 4, 9600)
    np.testing.assert_allclose(
        short[0], resample_poly(data[:, : 256 * 60], 160, 256, axis=-1), atol=1e-10
    )
    with pytest.raises(ValueError, match="120 seconds"):
        importer._signal(path, None, None)


def test_extended_manifest_cannot_be_downgraded_or_truncated(
    sessions: tuple[list[list[str]], np.ndarray],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pairs, _ = sessions
    output = tmp_path.resolve() / "visits"
    importer.prepare(
        output,
        ["2026-01-01", *pairs[0]],
        ["2026-01-02", *pairs[2]],
        160,
        "uV",
        enroll_second=pairs[1],
    )
    monkeypatch.setenv("NOHA_RECORDINGS", str(output))
    manifest = output / "manifest.json"
    original = manifest.read_text()
    manifest.write_text(original.replace("f32le-v2", "f32le-v1"))
    with pytest.raises(RecordingsError, match="local visit"):
        Recordings().preview(0)
    enrollment = output / "enrollment.f32"
    shortened = enrollment.read_bytes()[: 2 * 2 * 4 * 9600 * 4]
    enrollment.write_bytes(shortened)
    metadata = json.loads(original)
    metadata["enrollment"]["sha256"] = sha256(shortened).hexdigest()
    manifest.write_text(json.dumps(metadata))
    with pytest.raises(RecordingsError, match="local visit"):
        Recordings().preview(0)


def test_cap_offset_opt_in_keeps_amplitude_gate(tmp_path, sessions, monkeypatch):
    pairs, signals = sessions
    x = signals[0, 0] + 6000
    x[0, :640:2] += 3000  # Transient in one channel must fail its interval after centering.
    shifted = _csv(tmp_path / "offset.csv", x)
    enrollment = ["2026-01-01", shifted, pairs[0][1]]
    later = ["2026-01-02", *pairs[2]]
    output = tmp_path / "visits"
    with pytest.raises(ValueError, match="clean signal"):
        importer.prepare(output, enrollment, later, 160, "uV")
    importer.prepare(output, enrollment, later, 160, "uV", cap_offsets=True)
    monkeypatch.setenv("NOHA_RECORDINGS", str(output.resolve()))
    check = Recordings().preview(0)
    assert check.first == 14 and check.second == 15
    _csv(Path(shifted), x + 50000)
    with pytest.raises(ValueError, match="clean signal"):
        importer._signal(Path(shifted), 160, "uV", cap_offsets=True)
