"""Verify the fixed Dortmund protocol offline, using synthetic EDF records."""

from hashlib import sha256
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from data import dortmund as data


def _header() -> bytes:
    # Deliberately change channel order and vary the calibration by electrode.
    names = ["TP10", "AF7", "AF8", "TP9", *(f"X{i}" for i in range(60)), "Status"]

    def field(values: list[str], width: int) -> bytes:
        assert len(values) == data.SIGNALS
        return b"".join(s.encode().ljust(width) for s in values)

    def same(value: str, width: int) -> bytes:
        return field([value] * data.SIGNALS, width)

    return b"".join(
        [
            b"0".ljust(184),
            str(data.HEADER).encode().ljust(52),
            b"180     1       65  ",
            field(names, 16),
            same("", 80),
            same("uV", 8),
            field(["-65536", "-32767"] + ["-32768"] * 63, 8),
            field(["65534", "32768"] + ["32767"] * 63, 8),
            same("-32768", 8),
            same("32767", 8),
            same("", 80),
            same("1000", 8),
            same("", 32),
        ]
    )


def test_channel_mapping_scale_offset_and_incomplete_record():
    header = _header()
    indices, scale, offset = data._layout(header)
    assert indices == [1, 2, 3, 0]
    np.testing.assert_allclose(scale * 1e6, [1, 1, 1, 2])
    np.testing.assert_allclose(offset * 1e6, [1, 0, 0, 0], atol=1e-10)
    for corrupt in (
        header[:-1],
        header.replace(b"TP10", b"AF7 "),
        header.replace(b"AF8", b"AF4"),
        header.replace(b"uV", b"mV"),
        header.replace(b"1000", b"2000"),
        header.replace(b"-32768", b"-32767"),
        header.replace(b"180 ", b"119 "),
        header.replace(b"32767 ", b"NaN   "),
    ):
        with pytest.raises(ValueError):
            data._layout(corrupt)
    with pytest.raises(ValueError):
        data._compact(header, b"")


def test_eeg_mappings_resolution_cache_and_integrity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    person = data.DEVELOPMENT[0]
    header = _header()
    rows = np.zeros((60, 65, 1000), dtype="<i2")
    rows[:, :4] = np.array([4, 6, -3, 12])[None, :, None]
    # A one-second change distinguishes EDF record ordering from interleaved samples.
    rows[21, 2] = 15
    monkeypatch.setattr(data, "CACHE", tmp_path)
    pins = {}
    responses = []
    for cond, sign in zip(data.CONDITIONS, [1, -1], strict=True):
        path = data.path_for(person, 1, cond)
        raw = (sign * rows).tobytes()
        reduced = data._compact(header, raw)
        pins[path] = data.Checksums(*(sha256(b).hexdigest() for b in (header, raw, reduced)))
        responses.extend((header, raw))
    monkeypatch.setattr(data, "manifest", lambda: pins)
    mock = MagicMock(side_effect=responses)
    monkeypatch.setattr(data, "fetch", mock)
    pair = data.load(person, 1)
    assert pair.shape == (2, 4, 9600) and pair.dtype == np.float64
    np.testing.assert_allclose(pair[0, :, 80] * 1e6, [7, -3, 12, 8], atol=0.01)
    np.testing.assert_allclose(pair[1, :, 80] * 1e6, [-5, 3, -12, -8], atol=0.01)
    assert pair[0, 1, 21 * 160 + 80] * 1e6 == pytest.approx(15, abs=0.01)
    path = next(iter(pins))
    assert mock.call_args_list[0].args == (path, 0, 16_896)
    assert mock.call_args_list[1].args == (path, 7_816_896, 7_800_000, 23_416_896)
    np.testing.assert_array_equal(data.load(person, 1), pair)
    assert mock.call_count == 4
    files = list(tmp_path.iterdir())
    assert len(files) == 2
    assert all(f.stat().st_size == 153_600 and f.suffix == ".f32" for f in files)
    data._dest(path).write_bytes(bytes(data.COMPACT))
    mock.side_effect = [b"changed"]
    with pytest.raises(ValueError, match="header checksum"):
        data.load(person, 1)
    mock.side_effect = [header, b"changed"]
    with pytest.raises(ValueError, match="source checksum"):
        data.load(person, 1)


def test_exact_http_ranges(monkeypatch: pytest.MonkeyPatch):
    opener = MagicMock()
    response = opener.return_value.__enter__.return_value
    response.status = 206
    response.read.return_value = b"abc"
    monkeypatch.setattr(data, "urlopen", opener)
    for content in ["bytes 0-2/8", "bytes 1-3/9", "bytes 1-3/8 more", ""]:
        response.headers = {"Content-Range": content}
        with pytest.raises(ValueError, match="range"):
            data.fetch("example", 1, 3, 8)
    response.headers = {"Content-Range": "bytes 1-3/8"}
    assert data.fetch("example", 1, 3, 8) == b"abc"
    assert opener.call_args.args[0].get_header("Range") == "bytes=1-3"
    response.status = 200
    with pytest.raises(ValueError, match="range"):
        data.fetch("example", 1, 3, 8)
    response.status = 206
    response.read.return_value = b"ab"
    with pytest.raises(ValueError, match="length"):
        data.fetch("example", 1, 3, 8)


def test_metadata_selection_precedes_signal_analysis():
    ids = [f"sub-{i:03d}" for i in range(1, 609)]
    rows = ["participant_id\tsession1\tlate_ses1\tsession2\tlate_ses2"]
    for i, name in enumerate(ids):
        rows.append(f"{name}\tyes\t{int(i < 35)}\t{'yes' if i < 208 else 'no'}\t0")
    eligible = sorted(ids[35:208], key=lambda p: sha256(p.encode()).hexdigest())
    assert data._roster("\n".join(rows).encode()) == tuple(eligible[:40])
    with pytest.raises(ValueError):
        data._roster("\n".join(rows[:-1]).encode())


def test_sidecar_audit_prevents_misdated_or_misaligned_pairs(monkeypatch: pytest.MonkeyPatch):
    person = "sub-404"
    stem = data.path_for(person, 1, "EyesOpen").removesuffix("eeg.edf")
    index = f"{person}/{person}_sessions.tsv"
    files = {
        "participants.tsv": b"table",
        "participants.json": b"{}",
        "dataset_description.json": b"{}",
        index: b"session_id\trecording_year\nses-1\t2017\nses-2\t2022\n",
        stem + "eeg.json": (
            b'{"EEGReference":"FCz","SamplingFrequency":1000,"EEGChannelCount":64,'
            b'"RecordingType":"continuous","RecordingDuration":180}'
        ),
        stem + "events.tsv": b"onset\tduration\ttype\n1\tn/a\tboundary\n",
    }

    def repin() -> None:
        rows = "".join(f"{sha256(files[k]).hexdigest()}  {k}\n" for k in sorted(files))
        monkeypatch.setattr(data, "SIDECARS", sha256(rows.encode()).hexdigest())

    monkeypatch.setattr(data, "PEOPLE", (person,))
    monkeypatch.setattr(data, "_paths", lambda: [stem + "eeg.edf"])
    monkeypatch.setattr(data, "_roster", lambda _: (person,))
    monkeypatch.setattr(data, "fetch", files.__getitem__)
    repin()
    assert data.audit() == {5: 1}
    for key, old, new, reason in (
        (index, b"2022", b"2017", "calendar years"),
        (stem + "eeg.json", b"FCz", b"Cz", "measurement protocol"),
        (stem + "events.tsv", b"1\t", b"61\t", "Event"),
    ):
        original = files[key]
        files[key] = original.replace(old, new)
        with pytest.raises(ValueError, match="metadata or roster"):
            data.audit()
        repin()
        with pytest.raises(ValueError, match=reason):
            data.audit()
        files[key] = original
        repin()


def test_cohorts_and_paths():
    assert len(data.DEVELOPMENT) == 16 and len(data.VALIDATION) == 24
    assert data.DEVELOPMENT + data.VALIDATION == data.PEOPLE
    assert len(set(data.PEOPLE)) == 40
    assert list(data.PEOPLE) == sorted(data.PEOPLE, key=lambda p: sha256(p.encode()).digest())
    assert data.CHANNELS == ("AF7", "AF8", "TP9", "TP10")
    expected = [("1", "pre"), ("1", "post"), ("2", "pre"), ("2", "post")]
    for i, (visit, phase) in enumerate(expected, 1):
        for cond in ("EyesOpen", "EyesClosed"):
            assert data.path_for("sub-404", i, cond) == (
                f"sub-404/ses-{visit}/eeg/sub-404_ses-{visit}_task-{cond}_acq-{phase}_eeg.edf"
            )
    with pytest.raises(ValueError):
        data.path_for("sub-404", 0, "EyesClosed")
    with pytest.raises(ValueError):
        data.path_for("sub-000", 1, "EyesOpen")


def test_complete_distinct_pins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    assert len(data.manifest()) == 320
    rows = data.MANIFEST.read_text().splitlines()
    path = tmp_path / "checksums"
    monkeypatch.setattr(data, "MANIFEST", path)
    broken = rows[0].split()[:3] + rows[1].split()[3:]
    path.write_text("\n".join([rows[0], " ".join(broken), *rows[2:]]))
    with pytest.raises(ValueError):
        data.manifest()


@pytest.mark.slow
def test_complete_local_cache(monkeypatch: pytest.MonkeyPatch):
    pins = data.manifest()
    if any(not data._dest(path).is_file() for path in pins):
        pytest.skip("Optional Dortmund cache is incomplete")
    monkeypatch.setattr(data, "fetch", lambda *_: pytest.fail("Damaged cache"))
    data.prepare()
