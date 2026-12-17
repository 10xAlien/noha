"""Check local headset software and declared settings with synthetic EEG in memory."""

import argparse
import json
import os
import stat
import sys
import tomllib
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = (
    "numpy",
    "scipy",
    "mne",
    "mne-lsl",
    "pydantic",
    "fastapi",
    "uvicorn",
    "cryptography",
    "numba",
    "galois",
)


class CheckError(Exception):
    """Safe to print without revealing local names or configuration paths."""


def dependencies() -> str:
    if sys.version_info[:2] != (3, 12):
        raise CheckError("Use the project's Python 3.12 environment.")
    with (ROOT / "uv.lock").open("rb") as stream:
        pins = {p["name"]: p["version"] for p in tomllib.load(stream)["package"]}
    issues = []
    for package in PACKAGES:
        try:
            if version(package) != pins[package]:
                issues.append(package + " version")
        except PackageNotFoundError:
            issues.append(package + " missing")
    if issues:
        raise CheckError("Check the installed live environment for " + ", ".join(issues) + ".")
    return f"Python 3.12 and {len(PACKAGES)} live package versions match the project."


def models() -> str:
    from noha import alertness, encoder

    for source, report in (
        (encoder.MODEL, "recovery.json"),
        (alertness.WEARABLE, "alertness-headband-v1.json"),
    ):
        metrics = json.loads((ROOT / "ml/metrics" / report).read_bytes())
        if (
            source.is_symlink()
            or sha256(source.read_bytes()).hexdigest() != metrics["model_sha256"]
        ):
            raise CheckError(f"Restore the pinned {source.name} file.")
    identity = encoder.Encoder.load()
    wake = alertness.WakeModel.load()
    if not wake.wearable or not all(-1 <= identity.threshold(n) <= 1 for n in (12, 20)):
        raise CheckError("Check the live identity and headband wake models.")
    return "Identity and headband wake models load and match their recorded SHA-256 hashes."


def storage() -> str:
    """Metadata only. SessionStore.load() can initialize a Keychain item, so never call it."""
    configured = os.environ.get("NOHA_LIVE_VAULT_DIR")
    if configured is None:
        return "Session only. Stop clears the in-memory enrollment."
    if sys.platform != "darwin":
        raise CheckError(
            "Saved enrollment requires macOS. Unset NOHA_LIVE_VAULT_DIR for memory only."
        )
    root = Path(configured)
    if root.anchor != "/" or len(root.parts) < 2 or ".." in root.parts:
        raise CheckError("Set NOHA_LIVE_VAULT_DIR to an absolute private directory.")
    vault = root / "live-v1"
    for path in (*reversed(root.parents), root, vault):
        try:
            details = path.lstat()
        except FileNotFoundError:
            if path == vault:
                break
            raise CheckError("Create the private live directory with mode 700 first.") from None
        if not stat.S_ISDIR(details.st_mode):
            raise CheckError("Choose a physical directory with no symlinks in its path.")
        if path in (root, vault) and (
            details.st_uid != os.geteuid()
            or stat.S_IMODE(details.st_mode) != 0o700
            or not os.access(path, os.R_OK | os.W_OK | os.X_OK)
        ):
            raise CheckError(
                "Use a writable private directory owned by this account with mode 700."
            )
    return "Private directory permissions checked. Keychain access remains untested."


class Synthetic:
    """Exactly timed test packets. No outlet, socket, wall clock or headset."""

    def __init__(self, samples, rate):
        self.samples = samples
        self.rate = rate
        self.index = 0

    def clock(self):
        return 1 + max(0, self.index - 1) / self.rate

    def flush(self):
        return 0

    def close_stream(self):
        pass

    def pull_chunk(self, *, timeout, max_samples):
        import numpy as np

        start = self.index
        self.index += max_samples
        return self.samples[start : self.index], 1 + np.arange(start, self.index) / self.rate


def simulate(*, channels: str, units: str | None, rate: int, name: str | None) -> str:
    import numpy as np
    from noha import live
    from noha.matching import usable

    labels = [label.strip() for label in channels.split(",")]
    if not 4 <= len(labels) <= 128 or not 128 <= rate <= 1024 or rate % 2:
        raise CheckError("Use 4–128 channels and an even sampling rate from 128 to 1024 Hz.")
    outlet = os.environ.get("NOHA_LIVE_MUSE_UV", "noha-offline") if name is None else name
    try:
        zero = live._muse_zero(outlet)
        # Only an unbound StreamInfo is constructed. No resolver or inlet is created.
        backend = live._backend()
        info = backend.StreamInfo("noha-offline", "EEG", len(labels), rate, "float32", "test")
        info.set_channel_names(labels)
        if units is None:
            units = "absent" if zero is not None else "uV"
        if units != "absent":
            values = [unit.strip() for unit in units.split(",")]
            if len(values) not in (1, len(labels)):
                raise CheckError("Supply a single voltage unit or one unit per channel.")
            info.set_channel_units(values if len(values) > 1 else values[0])
        indices, _, montage = live._channels(info, unitless_muse=zero is not None)
        # Build packets in the publisher's order. The reader must return AF7, AF8, L, R.
        amplitudes = {"AF7": 10, "AF8": 20, "TP9": 30, "T9": 30, "TP10": 40, "T10": 40}
        samples = np.zeros((2 * rate, len(labels)), dtype=np.float32)
        wave = np.sin(2 * np.pi * 10 * np.arange(len(samples)) / rate)
        declared = info.get_channel_units()
        for index, label in enumerate(labels):
            channel = label.upper().removeprefix("EEG_")
            if channel in amplitudes:
                uv = wave * amplitudes[channel]
                samples[:, index] = (
                    uv + zero if zero is not None else uv * 1e-6 / live._scale(declared[index])
                )
        source = Synthetic(samples, rate)
        stream = live.LiveStream(source, info, source.clock, muse_zero=zero)
        try:
            data = np.concatenate([stream.read(0.5, fresh=i == 0) for i in range(4)], axis=1)
        finally:
            stream.close()
        if (
            data.shape != (4, 320)
            or not usable(data)
            or not np.allclose(np.ptp(data, axis=1) * 1e6, [20, 40, 60, 80], rtol=0.03)
        ):
            raise CheckError("Synthetic channel order, amplitude or contact checks failed.")
    except live.LiveError as exc:
        raise CheckError(str(exc)) from None
    mode = (
        f"operator-selected µV setting, zero {zero}"
        if zero is not None
        else "declared voltage units"
    )
    columns = ", ".join(str(i + 1) for i in indices)
    return f"{montage} from columns {columns}, {rate} Hz to 160 Hz, {mode}. Four synthetic blocks passed."


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--channels", default="TP9,AF7,AF8,TP10", help="CSV in publisher order")
    parser.add_argument("--units", help="One unit, CSV in publisher order, or absent")
    parser.add_argument("--rate", type=int, default=256, help="Declared integer rate in Hz")
    parser.add_argument("--name", help="Check the exact name locally without discovery")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    checks: dict[str, Any] = {}
    for label, run in (
        ("dependencies", dependencies),
        ("models", models),
        ("storage", storage),
        (
            "synthetic",
            lambda: simulate(
                channels=args.channels, units=args.units, rate=args.rate, name=args.name
            ),
        ),
    ):
        try:
            checks[label] = {"ok": True, "detail": run()}
        except CheckError as exc:
            checks[label] = {"ok": False, "detail": str(exc)}
        except (
            ImportError,
            OSError,
            KeyError,
            RuntimeError,
            ValueError,
            TypeError,
            AttributeError,
        ):
            checks[label] = {
                "ok": False,
                "detail": f"Check local {label} files and the selected live environment.",
            }
    ok = all(row["ok"] for row in checks.values())
    scope = "Offline configuration only. No live discovery, hardware test, Keychain access or signing."
    if args.json:
        print(json.dumps({"ok": ok, "scope": scope, "checks": checks}, indent=2))
    else:
        print(scope)
        for label, row in checks.items():
            print("PASS" if row["ok"] else "FAIL", label, "·", row["detail"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
