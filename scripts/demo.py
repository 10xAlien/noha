"""Supervise loopback-only services. Always clean up both on exit."""

import os
import secrets
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from noha.loopback import API, ENGINE_PORT, ORIGIN, WEB, WEB_PORT

ROOT = Path(__file__).resolve().parents[1]


def _prepare_source(mode: str) -> None:
    if any(os.getenv(key, "0") != "0" for key in ("NOHA_MUSE_V6", "NOHA_MUSE_V7")):
        from noha import muse_field

        try:
            if mode != "replay" or not muse_field.enabled():
                raise ValueError("Use Muse S only with the local replay launcher.")
            muse_field.verify_cache()
        except ValueError as exc:
            raise SystemExit(str(exc)) from None
        os.environ["NOHA_OFFLINE"] = "1"
        return
    if mode == "replay" and os.getenv("NOHA_MUSE") == "1":
        if "NOHA_RECORDINGS" in os.environ:
            raise SystemExit("Choose one source, NOHA_MUSE or NOHA_RECORDINGS.")
        from data import heroic

        if not (heroic.CACHE / heroic.FILENAME).is_file():
            if os.getenv("NOHA_OFFLINE") == "1":
                raise SystemExit(
                    "Place the verified HEROIC archive in data/cache/heroic first."
                )
            print("Downloading the public HEROIC Muse 2 archive (86 MB)…", flush=True)
            heroic.participants()


def main() -> None:
    stopping = False

    def stop(*_: object) -> None:
        nonlocal stopping
        stopping = True

    # Supervisors may signal the group more than once. Do not raise during cleanup.
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    mode = sys.argv[1]
    if mode not in ("mock", "replay", "headset"):
        raise SystemExit("Choose mock, replay or headset")
    os.environ["PORT"] = str(WEB_PORT)
    for port in [WEB_PORT, ENGINE_PORT]:
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(f"Port {port} is in use. Stop the local server and retry.")
    _prepare_source(mode)
    pairing = secrets.token_hex(32) if os.getenv("NOHA_UNIFIED") == "1" else ""
    testing = os.getenv("NOHA_E2E") in ("unified", "passkey") and os.getenv("NOHA_OPEN") == "0"
    if pairing and testing:
        pairing = os.environ.pop("NOHA_TEST_PAIR")
    processes: list[subprocess.Popen[bytes]] = []
    try:
        for name in (mode, "web"):
            env = os.environ.copy()
            if name == "replay" and pairing:
                env["NOHA_PAIRING"] = pairing
            processes.append(
                subprocess.Popen(["make", name], cwd=ROOT, start_new_session=True, env=env)
            )
        for url in (API + "/health", WEB):
            until = time.monotonic() + 90
            while True:
                if stopping:
                    return
                if any(proc.poll() is not None for proc in processes):
                    raise SystemExit(
                        "A demo service stopped. Check the startup messages above."
                    )
                try:
                    with urlopen(url, timeout=3) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError):
                    pass
                if time.monotonic() > until:
                    raise SystemExit(f"Timed out waiting for {url}")
                time.sleep(0.3)
        # WebAuthn uses a domain for its relying party. Both services still bind to IPv4 loopback.
        location = ORIGIN if mode == "replay" else WEB
        if mode == "replay" and os.getenv("NOHA_OFFLINE") == "1":
            location = ORIGIN + "/?view=authentication"
        if mode == "headset":
            location = ORIGIN + "/live"
        if pairing and not testing:
            location += "#pair=" + pairing
            print("Private local link · keep this terminal and URL private.", flush=True)
        print(f"Noha · {mode.upper()} · {location} · Ctrl-C to stop", flush=True)
        if os.environ.get("NOHA_OPEN", "1") == "1" and not os.environ.get("CI"):
            webbrowser.open(location)
        while not stopping:
            if any(proc.poll() is not None for proc in processes):
                raise SystemExit("A demo service exited unexpectedly")
            time.sleep(0.25)
    finally:
        for proc in processes:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        for proc in processes:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()


if __name__ == "__main__":
    main()
