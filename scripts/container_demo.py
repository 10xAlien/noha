"""Run the judge console in a single container. Publish only through Compose loopback."""

import os
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def prepare() -> str | None:
    """Return an actionable fallback reason. Verify inputs before advertising replay."""
    if os.getenv("NOHA_MOCK") == "1":
        return "Mock requested. Set NOHA_MOCK=0 to retry replay."
    # Friendbot rejects the default urllib client. A request without an
    # address checks availability without asking for test funds.
    probe = Request(
        "https://friendbot.stellar.org/",
        headers={"User-Agent": "Noha/0.1.0 (Stellar testnet local demo)"},
    )
    for attempt in range(3):
        try:
            with urlopen(probe, timeout=10):
                return "Unexpected Friendbot response. Check testnet status and restart."
        except HTTPError as error:
            if error.code == 400:
                break
        except OSError:
            pass
        if attempt < 2:
            time.sleep(attempt + 1)
    else:
        return "Friendbot is unavailable. Check testnet access and restart."
    for name, command, timeout, message in (
        (
            "HEROIC",
            [
                sys.executable,
                "-c",
                "from data.heroic import participants; assert 5 in participants()",
            ],
            300,
            "Check the HEROIC download and checksum. Retry with an empty recordings volume.",
        ),
        (
            "PhysioNet",
            [sys.executable, "-m", "data.eegmmidb", "--subjects", "1", "--runs", "3"],
            90,
            "Check the PhysioNet blink sample download and checksum, then restart.",
        ),
        (
            "Stellar",
            ["node", "scripts/deploy-testnet.mjs", "--demo"],
            360,
            "Check Stellar RPC, Friendbot and the release checksums, then restart.",
        ),
    ):
        # Retry interrupted downloads within the original time budget.
        # The deployer handles its own reads and submits each transaction once.
        deadline = time.monotonic() + timeout
        attempts = 1 if name == "Stellar" else 3
        for attempt in range(1, attempts + 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return message
            print(f"Noha · Checking {name} ({attempt}/{attempts})", flush=True)
            try:
                subprocess.run(
                    command, timeout=remaining, check=True, stderr=subprocess.DEVNULL
                )
                break
            except subprocess.CalledProcessError:
                if attempt == attempts:
                    return message
                time.sleep(attempt * 2)
            except (OSError, subprocess.TimeoutExpired):
                return message
    return None


def wait_ready(process: subprocess.Popen[bytes], url: str, timeout: int = 90) -> bool:
    until = time.monotonic() + timeout
    while time.monotonic() < until and process.poll() is None:
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except OSError:
            time.sleep(0.3)
    return False


def main() -> None:
    children: list[subprocess.Popen[bytes]] = []

    def stop(*_: object) -> None:
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    port = os.getenv("NOHA_PORT", "3000")
    print("Noha · Checking HEROIC, PhysioNet, Friendbot and Stellar testnet…", flush=True)
    try:
        reason = prepare()
        for mode in ("replay", "mock"):
            if mode == "replay" and reason:
                continue
            env = os.environ.copy()
            if mode == "replay":
                env.update(NOHA_MUSE="1", NOHA_TESTNET="1", NOHA_DEMO="1")
                module = "noha.replay"
            else:
                print(f"MOCK · {reason}", flush=True)
                env.update(NOHA_FALLBACK=reason or "Replay unavailable.")
                module = "apps.mock.server"
            engine = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    f"{module}:create_app",
                    "--factory",
                    "--host",
                    "0.0.0.0",
                    "--port",
                    "8787",
                    "--no-access-log",
                    "--log-level",
                    "critical",
                ],
                env=env,
            )
            children.append(engine)
            if wait_ready(engine, "http://127.0.0.1:8787/health"):
                break
            engine.terminate()
            engine.wait(timeout=5)
            children.remove(engine)
            reason = "Replay initialization failed. Verify the recording cache and rebuild."
        else:
            raise SystemExit("Noha engine unavailable. Rebuild the Docker image.")
        web = subprocess.Popen(
            ["node", "node_modules/next/dist/bin/next", "start", "-H", "0.0.0.0", "-p", "3000"],
            cwd="apps/web",
            stdout=subprocess.DEVNULL,
        )
        children.append(web)
        if not wait_ready(web, "http://127.0.0.1:3000/"):
            raise SystemExit("Noha web failed to start. Rebuild the Docker image.")
        label = "REPLAYED" if mode == "replay" else "MOCK"
        print(f"Noha · {label} · Open http://localhost:{port} · Ctrl-C to stop", flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        raise SystemExit("A Noha service stopped. Run make doctor and restart the demo.")
    finally:
        for child in children:
            child.terminate()
        for child in children:
            try:
                child.wait(timeout=4)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError):
        raise SystemExit(
            "Noha startup stopped. Run make doctor and rebuild the image."
        ) from None
