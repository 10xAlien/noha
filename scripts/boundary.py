"""Run two disjoint recorded probes through a single real local Wasm account."""

import argparse
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from secrets import randbelow, token_bytes

import numpy as np
from noha.boundary import authorize, public_frame
from noha.encoder import Matrix, normalize
from noha.vault.drift import DayProfile
from noha.vault.gate import Credential, UnlockError
from noha.vault.signing import Signature

from ml.eval import crossday, phase, sealed
from ml.eval.visits import HELD_OUT
from ml.train import joint
from ml.train import phase as spectral
from scripts import browser_proof

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "contracts/target/debug/examples"
JOURNAL = ROOT / ".cache" / "proof"
BOUNDARY = ["branch 90 10 490", "branch 91 0 500", "verified"]


AGENT = [
    "fund 500",
    "agent 5 495",
    "wrong_merchant denied",
    "over_budget denied",
    "heartbeat verified",
    "escalation 15 480",
    "replay denied",
    "totals 20 20",
    "verified",
]


PASSKEY = [
    "fund 500",
    "heartbeat verified",
    "single_factor denied",
    "passkey 150 350",
    "replay denied",
    "verified",
]


def sign_probe(
    local: sealed.Local,
    probe: Matrix | None,
    rule: int,
    guarded: bool,
    nonce: int | None = None,
) -> Signature | None:
    if probe is None:
        return None
    try:
        return authorize(
            local.reopen(), local.device, probe, rule, guarded=guarded, owner_nonce=nonce
        )
    except UnlockError:
        return None


@dataclass(frozen=True)
class Results:
    scheduled: int
    enrolled: int
    heartbeat: int
    restored: int
    completed: int


def synthetic_control() -> tuple[list[sealed.Local | None], list[tuple[Matrix, Matrix]]]:
    """Exercise the same vault, restore and XDR path in CI without participant data."""
    rng = np.random.default_rng(630)
    sessions = normalize(rng.normal(size=291) + rng.normal(scale=0.02, size=(4, 291)))
    device = token_bytes(32)
    credential = Credential.enroll(sessions[:2], device, profile=DayProfile(sealed.DEMO_CUTOFF))
    local = sealed.Local(device, credential.commitment, credential.sealed)
    return [local], [(sessions[2], sessions[3])]


def frames(
    *, synthetic: bool, guarded: bool, passkey: bool = False, use_phase: bool = False
) -> tuple[Results, list[bytes]]:
    roster: list[sealed.Local | None]
    probes: Sequence[tuple[Matrix | None, Matrix | None]]
    if synthetic:
        if use_phase:
            raise ValueError("The phase encoder requires public recordings")
        roster, probes = synthetic_control()
    else:
        model = spectral.train() if use_phase else joint.train()
        (roster,) = sealed.issue(model, phase.CUTOFF if use_phase else sealed.DEMO_CUTOFF, 1)
        probes = [
            (crossday.capture(model, i, 3, 4), crossday.capture(model, i, 3, 5))
            for i in HELD_OUT
        ]
    ready: list[bytes] = []
    enrolled = beats = restored = 0
    for local, (first, second) in zip(roster, probes, strict=True):
        if local is None:
            continue
        enrolled += 1
        pulse = sign_probe(local, first, 0, guarded)
        nonce = randbelow(2**63 - 103) + 103 if passkey else None
        rule = 2 if passkey else (4 if guarded else 1)
        payment = sign_probe(local.restore(), second, rule, guarded, nonce)
        beats += int(pulse is not None)
        restored += int(payment is not None)
        if pulse is not None and payment is not None:
            frame = public_frame(local.commitment, pulse, payment)
            ready.append(frame + nonce.to_bytes(8, "big") if nonce is not None else frame)
    return Results(len(roster), enrolled, beats, restored, len(ready)), ready


def run_host(frame: bytes, *, guarded: bool, passkey: bool = False) -> None:
    """Abort on any failed assertion or unrecognized response. Never copy host errors to a journal."""
    host = BIN / ("agent" if guarded else "boundary")
    expected = PASSKEY if passkey else (AGENT if guarded else BOUNDARY)
    run = subprocess.run(
        [host, "--passkey"] if passkey else [host],
        input=frame,
        capture_output=True,
        timeout=45,
        check=False,
    )
    if run.returncode != 0 or run.stdout.decode().splitlines() != expected:
        raise RuntimeError("Local Wasm account proof failed")


def log_entry(number: int, *, guarded: bool, passkey: bool = False) -> str:
    """All entries below are verified locally. No biometric or key identifiers."""
    calls = (
        (
            ("Setup", "Mock issuer funds 500", "Funded", 500, 0),
            ("Agent", "Approved merchant, 5", "Accepted", 495, 5),
            ("Agent", "Unlisted merchant, 1", "Rejected", 495, 5),
            ("Agent", "Over budget, 15", "Rejected", 495, 5),
            ("Joint", "Missing heartbeat, 15", "Rejected", 495, 5),
            ("Neural", "Heartbeat", "Accepted", 495, 5),
            ("Agent", "Missing neural proof, 15", "Rejected", 495, 5),
            ("Joint", "Escalation, 15", "Accepted", 480, 20),
            ("Joint", "Repeat transfer nonce", "Rejected", 480, 20),
        )
        if guarded
        else (
            ("Setup", "Mock issuer funds 500", "Funded", 500, 0),
            ("Shared", "Authorized heartbeat", "Accepted", 500, 0),
            ("90 s", "Transfer 10", "Accepted", 490, 10),
            ("90 s", "Repeat transfer nonce", "Rejected", 490, 10),
            ("90 s", "Report expiry", "False", 490, 10),
            ("91 s", "Identical transfer 10", "Rejected", 500, 0),
            ("91 s", "Report expiry", "True", 500, 0),
        )
    )
    if passkey:
        calls = (
            ("Setup", "Mock issuer funds 500", "Funded", 500, 0),
            ("Neural", "Heartbeat", "Accepted", 500, 0),
            ("Neural", "Missing passkey, 150", "Rejected", 500, 0),
            ("WebAuthn", "Missing neural proof, 150", "Rejected", 500, 0),
            ("Joint", "Neural + virtual passkey, 150", "Accepted", 350, 150),
            ("Joint", "Duplicate transfer", "Rejected", 350, 150),
        )
    return (
        "\n".join(
            f"| {number} | {where} | {action} | {outcome} | {wallet} | {merchant} |"
            for where, action, outcome, wallet, merchant in calls
        )
        + "\n"
    )


def run(
    *, synthetic: bool, guarded: bool, passkey: bool = False, use_phase: bool = False
) -> Path:
    source = "Synthetic control" if synthetic else "Public EEG replay · OpenNeuro ds004148"
    if not synthetic:
        source += " · spectral shape and phase" if use_phase else " · joint encoder"
    print(
        f"{source} · local Soroban Wasm · simulated clock · no network transaction", flush=True
    )
    title = "Agent escalation" if guarded else "Local presence boundary"
    detail = (
        "An agent spends under a merchant budget and requests escalation. "
        if guarded
        else "Each case forks one post-heartbeat ledger. Only the timestamp changes. "
    )
    if passkey:
        guarded = True
        title = "High-value authorization"
        detail = "Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. "
        print(detail.strip(), flush=True)
    if not (BIN / ("agent" if guarded else "boundary")).is_file():
        raise RuntimeError("Run make proof-build first")
    stats, requests = frames(
        synthetic=synthetic, guarded=guarded, passkey=passkey, use_phase=use_phase
    )
    print(
        f"Enrolled {stats.enrolled}/{stats.scheduled}. Heartbeat proofs {stats.heartbeat}. Restored payment proofs {stats.restored}."
    )
    print(
        f"Both neural signatures verified for {stats.completed}/{stats.enrolled} enrolled credentials.",
        flush=True,
    )
    if passkey and requests:
        requests = browser_proof.attach(requests)
    JOURNAL.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = JOURNAL / (token_bytes(12).hex() + ".md")
    with path.open("x") as log:
        log.write(
            f"# {title} · {source}\n\n"
            "Local Soroban Wasm host, private network ID, simulated clock and issuer. "
            f"{detail}"
            "Units are local fixtures. No Stellar ledger submissions or fees.\n\n"
            f"Scheduled {stats.scheduled}, enrolled {stats.enrolled}, heartbeat signatures "
            f"{stats.heartbeat}, restored signatures {stats.restored}, complete pairs {stats.completed}. "
            "Only complete pairs enter the host. Each case uses a fresh ledger.\n\n"
            "| Case | Branch | Call | Result | Wallet | Recipient |\n"
            "| ---: | --- | --- | --- | ---: | ---: |\n"
        )
        for i, frame in enumerate(requests, 1):
            try:
                run_host(frame, guarded=guarded, passkey=passkey)
            except (OSError, RuntimeError, subprocess.SubprocessError):
                log.write(f"\nLocal case {i} aborted. Its outcomes are unverified.\n")
                raise
            log.write(log_entry(i, guarded=guarded, passkey=passkey))
            log.flush()
    if not requests:
        raise RuntimeError("No credential completed both proofs. No local transfers run.")
    print(f"Local account cases verified: {len(requests)}.")
    if passkey:
        print(
            "  Neural alone and passkey alone denied. Together paid 150. Duplicate denied. Balance 350."
        )
    elif guarded:
        print(
            "  Agent paid 5. Unlisted merchant, over-budget and missing-factor requests failed."
        )
        print(
            "  Agent + neural approval paid 15 after heartbeat. Duplicate denied. Balance 480."
        )
    else:
        print("  +90 s   Paid 10. Balance 490. Reusing the nonce failed.")
        print(
            "  +91 s   Same signed payment denied after heartbeat expiry. Balance 500. Recipient and allowance unchanged."
        )
    if not synthetic:
        print("Research replay only. No liveness challenge. Wrong-person unlocks are possible.")
    print(f"Local call journal written to {path.relative_to(ROOT)}")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    signal = parser.add_mutually_exclusive_group()
    signal.add_argument("--synthetic", action="store_true", help="Run the synthetic CI control")
    signal.add_argument(
        "--phase", action="store_true", help="Use the frozen spectral shape and phase encoder"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--passkey",
        action="store_true",
        help="Require both EEG and a virtual WebAuthn authenticator",
    )
    mode.add_argument(
        "--agent",
        action="store_true",
        help="Exercise delegated merchant purchases and escalation",
    )
    args = parser.parse_args()
    run(
        synthetic=args.synthetic, guarded=args.agent, passkey=args.passkey, use_phase=args.phase
    )
