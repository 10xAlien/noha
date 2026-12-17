"""Local proof controls. No wallet, browser or network connection required."""

import tarfile
from hashlib import sha256
from io import BytesIO
from subprocess import CompletedProcess
from unittest.mock import Mock

import pytest
from noha.boundary import digest, public_frame
from noha.vault.signing import Signature

from scripts import boundary, proof_build


def test_fixed_routes_are_distinct():
    assert len({digest(0), digest(1), digest(0, guarded=True), digest(4, guarded=True)}) == 4
    with pytest.raises(ValueError):
        digest(4)
    with pytest.raises(ValueError):
        digest(1, guarded=True)
    a = Signature(bytes(1312), bytes(2420))
    with pytest.raises(ValueError):
        public_frame(a.commitment, a, Signature(bytes([1]) * 1312, a.signature))
    with pytest.raises(ValueError):
        public_frame(a.commitment, a, Signature(a.public_key, b"short"))


@pytest.mark.parametrize("guarded", [True, False])
def test_host_exits_and_journals(monkeypatch, tmp_path, guarded):
    (tmp_path / ("agent" if guarded else "boundary")).touch()
    monkeypatch.setattr(boundary, "BIN", tmp_path)
    monkeypatch.setattr(boundary, "JOURNAL", tmp_path)
    monkeypatch.setattr(boundary, "ROOT", tmp_path)
    expected = boundary.AGENT if guarded else boundary.BOUNDARY
    result = CompletedProcess([], 0, ("\n".join(expected) + "\n").encode(), b"")
    host = Mock(return_value=result)
    monkeypatch.setattr(boundary.subprocess, "run", host)
    monkeypatch.setattr(
        boundary, "frames", lambda **kw: (boundary.Results(1, 1, 1, 1, 1), [b"private"])
    )
    path = boundary.run(synthetic=True, guarded=guarded)
    journal = path.read_text()
    assert journal.count("| 1 | ") == (9 if guarded else 7)
    assert "Synthetic control" in journal and "private" not in journal.replace(
        "private network", ""
    )
    assert "Rejected" in journal
    result.returncode = 1
    with pytest.raises(RuntimeError):
        boundary.run_host(b"frame", guarded=guarded)
    result.returncode = 0
    result.stdout = b"verified\n"
    with pytest.raises(RuntimeError):
        boundary.run_host(b"frame", guarded=guarded)


def test_pinned_extraction_copies_only_the_named_binary(tmp_path):
    archive = tmp_path / "archive"
    output = tmp_path / "binary"
    with tarfile.open(archive, "w:gz") as tar:
        for name in ("stellar", "other"):
            item = tarfile.TarInfo(name)
            item.size = 3
            tar.addfile(item, BytesIO(b"abc"))
    with pytest.raises(ValueError, match="checksum"):
        proof_build.verified_binary(archive, "00" * 32, output)
    assert not output.exists()
    proof_build.verified_binary(archive, sha256(archive.read_bytes()).hexdigest(), output)
    assert output.read_bytes() == b"abc"
    assert output.stat().st_mode & 0o777 == 0o700
    assert not (tmp_path / "other").exists()


def test_phase_path_uses_frozen_cutoff(monkeypatch):
    model = object()
    monkeypatch.setattr(boundary.spectral, "train", lambda: model)

    def enroll(selected, cutoff, runs):
        assert selected is model and cutoff == 0.8375191198884061 and runs == 1
        return [[None] * 16]

    seen = []

    def capture(selected, person, visit, minute):
        assert selected is model and visit == 3 and minute in {4, 5}
        seen.append((person, minute))

    monkeypatch.setattr(boundary.sealed, "issue", enroll)
    monkeypatch.setattr(boundary.crossday, "capture", capture)
    options = {"guarded": True, "passkey": True, "use_phase": True}
    stats, frames = boundary.frames(synthetic=False, **options)
    assert seen == [(i, m) for i in range(45, 61) for m in (4, 5)]
    assert not frames and stats == boundary.Results(16, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        boundary.frames(synthetic=True, **options)


def test_passkey_account_log_needs_complete_host_receipt(monkeypatch, tmp_path):
    (tmp_path / "agent").touch()
    for key in ("BIN", "ROOT", "JOURNAL"):
        monkeypatch.setattr(boundary, key, tmp_path)
    monkeypatch.setattr(
        boundary, "frames", lambda **kw: (boundary.Results(1, 1, 1, 1, 1), [b"test"])
    )
    monkeypatch.setattr(boundary.browser_proof, "attach", lambda frames: [frames[0] + b"proof"])
    receipt = CompletedProcess([], 0, ("\n".join(boundary.PASSKEY) + "\n").encode(), b"")
    host = Mock(return_value=receipt)
    monkeypatch.setattr(boundary.subprocess, "run", host)
    path = boundary.run(synthetic=True, guarded=False, passkey=True)
    assert host.call_args.args[0] == [tmp_path / "agent", "--passkey"]
    assert host.call_args.kwargs["input"] == b"testproof"
    recorded = path.read_text()
    assert (
        recorded.count("| 1 | ") == 6
        and "Duplicate transfer" in recorded
        and "testproof" not in recorded
    )
    receipt.stdout = b"verified\n"
    with pytest.raises(RuntimeError):
        boundary.run(synthetic=True, guarded=False, passkey=True)
    (rejected,) = set(tmp_path.glob("*.md")) - {path}
    assert "unverified" in rejected.read_text() and "Accepted" not in rejected.read_text()
