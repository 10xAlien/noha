"""Exercise startup decisions without downloading data or requesting funds."""

import subprocess
from email.message import Message
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

from scripts import container_demo as demo


@pytest.fixture
def startup(monkeypatch: pytest.MonkeyPatch) -> tuple[Mock, Mock]:
    monkeypatch.delenv("NOHA_MOCK", raising=False)
    probe = Mock(
        side_effect=HTTPError("https://friendbot.stellar.org/", 400, "", Message(), None)
    )
    run = Mock()
    monkeypatch.setattr(demo, "urlopen", probe)
    monkeypatch.setattr(demo.subprocess, "run", run)
    monkeypatch.setattr(demo.time, "sleep", Mock())
    return probe, run


def test_replay_checks_both_recordings_and_testnet_before_startup(
    startup: tuple[Mock, Mock],
) -> None:
    probe, run = startup
    assert demo.prepare() is None
    request = probe.call_args.args[0]
    assert request.full_url == "https://friendbot.stellar.org/"
    assert request.get_header("User-agent").startswith("Noha/")
    assert run.call_count == 3
    assert run.call_args.args[0] == ["node", "scripts/deploy-testnet.mjs", "--demo"]


@pytest.mark.parametrize("failure", range(3))
def test_missing_dataset_or_network_uses_mock(startup: tuple[Mock, Mock], failure: int) -> None:
    _, run = startup
    run.side_effect = [None] * failure + [subprocess.TimeoutExpired("test", 1)]
    assert demo.prepare()
    assert run.call_count == failure + 1


def test_friendbot_unreachable_and_explicit_mock(
    startup: tuple[Mock, Mock], monkeypatch: pytest.MonkeyPatch
) -> None:
    probe, run = startup
    probe.side_effect = OSError("offline")
    assert "Friendbot" in (demo.prepare() or "")
    assert probe.call_count == 3
    monkeypatch.setenv("NOHA_MOCK", "1")
    assert "Mock requested" in (demo.prepare() or "")
    assert probe.call_count == 3
    run.assert_not_called()


def test_interrupted_download_recovers_without_repeating_deployment(
    startup: tuple[Mock, Mock],
) -> None:
    _, run = startup
    interrupted = subprocess.CalledProcessError(1, "download")
    run.side_effect = [interrupted, None, interrupted, None, None]
    assert demo.prepare() is None
    commands = [call.args[0] for call in run.call_args_list]
    assert commands[0] == commands[1]
    assert commands[2] == commands[3]
    assert commands[4] == ["node", "scripts/deploy-testnet.mjs", "--demo"]


def test_download_exhaustion_and_deployment_failure(startup: tuple[Mock, Mock]) -> None:
    _, run = startup
    failed = subprocess.CalledProcessError(1, "unavailable")
    run.side_effect = [failed] * 3
    assert "HEROIC" in (demo.prepare() or "")
    assert run.call_count == 3
    run.side_effect = [None, None, failed]
    assert "RPC" in (demo.prepare() or "")
    assert run.call_count == 6
