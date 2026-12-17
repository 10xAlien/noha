"""Terminal preflight uses synthetic metadata and cannot touch an outlet or Keychain."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from noha import encoder, live
from noha.vault.session_store import SessionStore

from scripts import live_check as check


class Metadata:
    """Unbound StreamInfo substitute for environments without optional MNE-LSL."""

    def __init__(self, name, stype, count, rate, dtype, source):
        assert name == "noha-offline" and source == "test"
        self.stype = stype
        self.n_channels = count
        self.sfreq = rate
        self.dtype = np.float32
        self.units = None

    def set_channel_names(self, names):
        self.names = names

    def set_channel_units(self, units):
        self.units = [units] * self.n_channels if isinstance(units, str) else units

    def get_channel_units(self):
        return self.units

    def get_channel_names(self):
        return self.names

    def get_channel_types(self):
        return None


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    for key in ("NOHA_LIVE_MUSE_UV", "NOHA_LIVE_MUSE_ZERO", "NOHA_LIVE_VAULT_DIR"):
        monkeypatch.delenv(key, raising=False)
    blocked = Mock(side_effect=AssertionError("Hardware discovery and vault access forbidden"))
    backend = SimpleNamespace(
        StreamInfo=Metadata, resolve_streams=blocked, StreamInlet=blocked, StreamOutlet=blocked
    )
    monkeypatch.setattr(live, "_backend", lambda: backend)
    monkeypatch.setattr(live, "open_stream", blocked)
    monkeypatch.setattr(SessionStore, "__init__", blocked)


@pytest.mark.parametrize("rate", [128, 160, 256, 512, 1024])
def test_reordered_mixed_units_and_rate(rate):
    detail = check.simulate(
        channels="AF8,AUX,EEG_TP10,TP9,AF7", units="V,none,mV,µV,uV", rate=rate, name=None
    )
    assert "AF7/AF8/TP9/TP10 from columns 5, 1, 4, 3" in detail


@pytest.mark.parametrize("zero", ["0", "825"])
def test_operator_unitless_configuration_requires_exact_name_and_layout(monkeypatch, zero):
    monkeypatch.setenv("NOHA_LIVE_MUSE_UV", "private name")
    monkeypatch.setenv("NOHA_LIVE_MUSE_ZERO", zero)
    args = {
        "channels": "TP9,AF7,AF8,TP10",
        "units": "absent",
        "rate": 256,
        "name": "private name",
    }
    assert f"zero {zero}" in check.simulate(**args)
    for bad in (
        {"name": "other"},
        {"units": "V"},
        {"rate": 512},
        {"channels": "AF7,AF8,T9,T10"},
    ):
        with pytest.raises(check.CheckError):
            check.simulate(**(args | bad))


def test_storage_checks_metadata_without_creating_or_opening_vault(tmp_path, monkeypatch):
    assert "Session only" in check.storage()
    monkeypatch.setattr(check.sys, "platform", "darwin")
    path = tmp_path.resolve() / "private"
    monkeypatch.setenv("NOHA_LIVE_VAULT_DIR", str(path))
    with pytest.raises(check.CheckError, match="Create"):
        check.storage()
    assert not path.exists()
    path.mkdir(mode=0o700)
    assert "Keychain access remains untested" in check.storage()
    assert not list(path.iterdir())
    (path / "live-v1").symlink_to(path)
    with pytest.raises(check.CheckError, match="symlinks"):
        check.storage()
    path.chmod(0o755)
    with pytest.raises(check.CheckError, match="mode 700"):
        check.storage()


def test_model_files_and_dependency_failure(monkeypatch, tmp_path):
    assert "SHA-256" in check.models()
    corrupt = tmp_path / "metric-v1.json"
    corrupt.write_text("{}")
    monkeypatch.setattr(encoder, "MODEL", corrupt)
    with pytest.raises(check.CheckError, match="pinned"):
        check.models()
    monkeypatch.setattr(check, "version", Mock(side_effect=check.PackageNotFoundError))
    with pytest.raises(check.CheckError, match="mne-lsl missing"):
        check.dependencies()


def test_report_nonzero_on_bad_settings_and_omits_private_data(monkeypatch, capsys):
    monkeypatch.setattr(check, "dependencies", lambda: "fixture")
    assert check.main(["--json"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"]
    monkeypatch.setenv("NOHA_LIVE_VAULT_DIR", "private-directory")
    assert check.main(["--name", "private outlet", "--units", "absent", "--json"]) == 1
    output = capsys.readouterr().out
    assert "private outlet" not in output and "private-directory" not in output
    report = json.loads(output)
    assert not report["ok"]
    assert not report["checks"]["storage"]["ok"] and not report["checks"]["synthetic"]["ok"]
