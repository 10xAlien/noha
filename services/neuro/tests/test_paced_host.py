"""Verify the two-stage pipe contract without starting a process or calling a ledger."""

from io import BytesIO, StringIO
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from noha.vault.signing import Signature

from scripts import paced


@pytest.fixture
def host(monkeypatch):
    host = MagicMock()
    host.__enter__.return_value = host
    host.stdin = BytesIO()
    host.returncode = 0
    host.poll.return_value = 0
    monkeypatch.setattr(paced.subprocess, "Popen", Mock(return_value=host))
    monkeypatch.setattr(paced.select, "select", lambda *_: ([True], [], []))
    return host


def attempt(host, monkeypatch, *, admit=True, reply=None, receipt=paced.HEARTBEAT, seconds=0):
    pulse = Signature(b"k" * 1312, b"h" * 2420)
    signature = Signature(pulse.public_key, b"p" * 2420)
    local = SimpleNamespace(commitment=pulse.commitment, restore=Mock())
    log = StringIO()

    def read(_fd, _size):
        assert host.stdin.getvalue() == pulse.commitment + pulse.public_key + pulse.signature
        local.restore.assert_not_called()
        return receipt

    monkeypatch.setattr(paced.os, "read", read)
    monkeypatch.setattr(paced, "monotonic", Mock(side_effect=[100, 100 + seconds]))

    def fresh():
        assert receipt == paced.HEARTBEAT and "Authorized heartbeat" in log.getvalue()
        local.restore.assert_called_once()
        return object()

    def sign(rebound, reading, rule, guarded):
        assert rebound is local.restore.return_value and reading is not None
        assert rule == 1 and guarded is False
        return signature if admit else None

    monkeypatch.setattr(paced, "sign_probe", sign)
    host.communicate.return_value = (reply or (paced.FULL if admit else paced.DENIED), None)
    ok = paced.exchange(local, pulse, fresh, log, 1)
    host.communicate.assert_called_once_with(
        input=signature.signature if admit else b"", timeout=paced.BUDGET - seconds
    )
    assert ok is admit
    return log.getvalue()


def test_confirmed_heartbeat_gates_probe_and_all_branches(host, monkeypatch):
    log = attempt(host, monkeypatch, seconds=3)
    assert log.count("| 1 |") == 10
    assert log.count("| Repeat transfer nonce | Rejected |") == 2
    assert "| 91 s | Identical transfer 10 | Rejected | 500 | 0 |" in log


def test_no_payment_or_fabricated_time_branches_after_denial(host, monkeypatch):
    log = attempt(host, monkeypatch, admit=False)
    assert log.count("| 1 |") == 3 and "No payment submitted" in log
    assert "Transfer 10" not in log


@pytest.mark.parametrize(
    "bad", [b"", b"heartbeat pending\n", b"heartbeat verified\nverified\n"]
)
def test_no_probe_before_confirmation(host, monkeypatch, bad):
    host.poll.return_value = None
    with pytest.raises(RuntimeError, match="confirmation"):
        attempt(host, monkeypatch, receipt=bad)
    host.communicate.assert_not_called()
    host.kill.assert_called_once()
    host.wait.assert_called_once()


def test_timeout_does_not_release_signature(host, monkeypatch):
    with pytest.raises(TimeoutError):
        attempt(host, monkeypatch, seconds=50)
    host.communicate.assert_not_called()


@pytest.mark.parametrize("reply", [b"verified\n", paced.DENIED, paced.FULL + b"extra\n"])
def test_unverified_receipts_fail(host, monkeypatch, reply):
    with pytest.raises(RuntimeError, match="verification failed"):
        attempt(host, monkeypatch, reply=reply)
