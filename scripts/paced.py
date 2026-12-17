"""Read a new short probe only after Wasm has confirmed the heartbeat."""

import argparse
import os
import select
import subprocess
from collections.abc import Callable
from pathlib import Path
from secrets import SystemRandom, token_bytes
from time import monotonic
from typing import TextIO

from noha.boundary import public_frame
from noha.encoder import Matrix
from noha.vault.signing import Signature

from data import visits
from ml.eval import crossday, paced, phase, sealed
from ml.eval.visits import HELD_OUT
from ml.train.phase import train
from scripts.boundary import BIN, JOURNAL, ROOT, sign_probe, synthetic_control

CAPTURE_SECONDS = 40
BUDGET = 90 - CAPTURE_SECONDS
HEARTBEAT = b"heartbeat verified\n"
FULL = b"branch 40 10 490\nbranch 90 10 490\nbranch 91 0 500\nverified\n"
DENIED = b"payment absent\nverified\n"


def _post_beat(case: int, paid: bool) -> str:
    if not paid:
        return f"| {case} | Local | No payment submitted | Denied | 500 | 0 |\n"
    lines: list[str] = []
    for age in (40, 90, 91):
        if age <= 90:
            lines.append(f"| {case} | {age} s | Transfer 10 | Accepted | 490 | 10 |")
            lines.append(f"| {case} | {age} s | Repeat transfer nonce | Rejected | 490 | 10 |")
            lines.append(f"| {case} | {age} s | Report expiry | False | 490 | 10 |")
        else:
            lines.append(f"| {case} | {age} s | Identical transfer 10 | Rejected | 500 | 0 |")
            lines.append(f"| {case} | {age} s | Report expiry | True | 500 | 0 |")
    return "\n".join(lines) + "\n"


def exchange(
    local: sealed.Local,
    pulse: Signature,
    fresh: Callable[[], Matrix | None],
    log: TextIO,
    case: int,
) -> bool:
    """No read-ahead. Either send a bound signature or close stdin without a payment."""
    if (
        pulse.commitment != local.commitment
        or len(pulse.public_key) != 1312
        or len(pulse.signature) != 2420
    ):
        raise ValueError("Unexpected heartbeat proof")
    start = local.commitment + pulse.public_key + pulse.signature
    with subprocess.Popen(
        [BIN / "boundary", "--paced"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as host:
        try:
            if host.stdin is None or host.stdout is None:
                raise RuntimeError("Host pipes unavailable")
            host.stdin.write(start)
            host.stdin.flush()
            if (
                not select.select([host.stdout], [], [], 30)[0]
                or os.read(host.stdout.fileno(), 128) != HEARTBEAT
            ):
                raise RuntimeError("Missing local heartbeat confirmation")
            deadline = monotonic() + BUDGET
            log.write(
                f"| {case} | Setup | Mock issuer funds 500 | Funded | 500 | 0 |\n"
                f"| {case} | Shared | Authorized heartbeat | Accepted | 500 | 0 |\n"
            )
            log.flush()
            rebound = local.restore()
            payment = sign_probe(rebound, fresh(), 1, False)
            wire = b""
            if payment is not None:
                frame = public_frame(local.commitment, pulse, payment)
                wire = frame[len(start) :]
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError("Local processing exceeded the remaining time budget")
            result, _ = host.communicate(input=wire, timeout=remaining)
            if host.returncode != 0 or result != (FULL if wire else DENIED):
                raise RuntimeError("Paced account verification failed")
            log.write(_post_beat(case, bool(wire)))
            log.flush()
            return bool(wire)
        finally:
            if host.poll() is None:
                host.kill()
                host.wait()


def run(*, synthetic: bool) -> Path:
    source = (
        "Synthetic control" if synthetic else "OpenNeuro ds004148 · spectral shape and phase"
    )
    print(f"{source} · isolated Soroban Wasm · simulated capture and ledger time", flush=True)
    print("A 40 s payment reading starts only after local heartbeat confirmation.", flush=True)
    roster: list[sealed.Local | None]
    if synthetic:
        roster, pairs = synthetic_control()

        def read(index: int, heartbeat: bool) -> Matrix | None:
            return pairs[index][0 if heartbeat else 1]
    else:
        model = train()
        (roster,) = sealed.issue(model, phase.CUTOFF, 1)
        visits.prepare_return((4, 5))

        def read(index: int, heartbeat: bool) -> Matrix | None:
            person = HELD_OUT[index]
            if heartbeat:
                return crossday.capture(model, person, 3, 4)
            return paced.short_read(model, person, 5)

    ids = list(range(len(roster)))
    SystemRandom().shuffle(ids)
    enrolled = sum(x is not None for x in roster)
    JOURNAL.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = JOURNAL / (token_bytes(12).hex() + ".md")
    beats = paid = 0
    with path.open("x") as log:
        log.write(
            f"# Sequential replay · {source}\n\n"
            "Local Wasm host. The payment reading begins after the host confirms the heartbeat. "
            "Both capture duration and ledger timestamps are simulated. Each branch uses the same "
            "post-heartbeat state. Units are fixtures. No network transaction or fee.\n\n"
            f"Scheduled {len(ids)}, enrolled {enrolled}. Only successful heartbeat proofs enter the host. "
            "Case numbers are shuffled.\n\n"
            "| Case | Branch | Call | Result | Wallet | Recipient |\n"
            "| ---: | --- | --- | --- | ---: | ---: |\n"
        )
        for i in ids:
            local = roster[i]
            if local is None:
                continue
            pulse = sign_probe(local, read(i, True), 0, False)
            if pulse is None:
                continue
            try:
                paid += int(exchange(local, pulse, lambda i=i: read(i, False), log, beats + 1))
            except Exception:
                log.write(f"\nCase {beats + 1} aborted. Remaining results unverified.\n")
                raise
            beats += 1
        summary = f"Enrolled {enrolled}/{len(ids)}. Heartbeats {beats}. Restored transfers {paid}. No transfer after {beats - paid} confirmed heartbeats."
        log.write(f"\n{summary}\n")
    print(summary)
    print(f"Local call journal written to {path.relative_to(ROOT)}")
    if not paid:
        raise RuntimeError("No valid sequential payment. No time-boundary evidence.")
    print(
        "Same signed payment at +40 s and +90 s succeeded on separate forks. At +91 s it failed."
    )
    print("Replay only. No physical timing, liveness or network payment.")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic", action="store_true")
    run(synthetic=parser.parse_args().synthetic)
