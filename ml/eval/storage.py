"""Reopen temporary, encrypted local vaults on the reserved ds007176 follow-up."""

import json
from contextlib import ExitStack
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from unittest.mock import patch

import numpy as np
from noha.encoder import Matrix
from noha.joint import JointEncoder
from noha.vault.drift import DayProfile
from noha.vault.gate import UnlockError
from noha.vault.keystore import MemoryKeyStore
from noha.vault.store import LocalVault, VaultError

from data import holdout as data
from data import longterm, visits
from ml.eval import holdout

OUTPUT = Path(__file__).parents[1] / "metrics" / "storage.local.json"
MAX_FAILURES = 3


def _offline(*_args: object, **_kwargs: object) -> bytes:
    raise RuntimeError("Missing or invalid local recording. This experiment is offline.")


@dataclass(frozen=True, slots=True, repr=False)
class Enrollment:
    directory: Path
    keys: MemoryKeyStore
    commitment: bytes

    def reopen(self) -> LocalVault:
        return LocalVault(self.directory, keys=self.keys)


@dataclass
class Counts:
    verified: int = 0
    denied: int = 0
    unusable: int = 0
    not_enrolled: int = 0


def _issue(
    model: JointEncoder, adjustment: holdout.Adjustment, root: Path, cleanup: ExitStack
) -> tuple[list[Enrollment | None], int]:
    """Release the enrollment inputs before any return is acquired."""
    roster: list[Enrollment | None] = []
    unusable = 0
    profile = DayProfile(holdout.CUTOFF)
    for person in data.PEOPLE:
        first, second = (holdout.capture(model, adjustment, person, k) for k in (1, 2))
        if first is None or second is None:
            unusable += 1
            roster.append(None)
            continue
        directory = Path(mkdtemp(dir=root))
        keys = MemoryKeyStore()
        try:
            pin = LocalVault(directory, keys=keys).enroll(
                np.stack([first, second]), profile=profile, max_failures=MAX_FAILURES
            )
        except VaultError as error:
            cause = error.__context__
            if not isinstance(cause, ValueError) or str(cause) != "Insufficient reliable bits":
                raise
            roster.append(None)
            continue
        owner = Enrollment(directory, keys, pin)
        cleanup.callback(owner.reopen().delete)
        roster.append(owner)
    return roster, unusable


def _prove(owner: Enrollment, probe: Matrix, seen: set[bytes]) -> bool:
    """One reservation per readable return. No second attempt to classify a failure."""
    try:
        proof = owner.reopen().prove(probe, expected_commitment=owner.commitment)
    except VaultError as error:
        # Offline accounting only. The public API deliberately suppresses the cause.
        # Abort on lockout, I/O, corrupt state or any unrecognized failure.
        if type(error) is VaultError and isinstance(error.__context__, UnlockError):
            return False
        raise
    proof.verify(expected_commitment=owner.commitment, expected_challenge=proof.challenge)
    if proof.challenge in seen:
        raise RuntimeError("Repeated offline challenge")
    seen.add(proof.challenge)
    return True


def report() -> dict[str, object]:
    """A single fresh issuance with the unchanged held-out model and site adjustment."""
    data.manifest()
    with (
        patch.object(visits, "fetch", _offline),
        patch.object(longterm, "fetch", _offline),
        TemporaryDirectory() as tmp,
        ExitStack() as cleanup,
    ):
        model = holdout.original.train()
        adjustment = holdout.Adjustment.fit(holdout.development(model))
        roster, unusable = _issue(model, adjustment, Path(tmp).resolve(), cleanup)
        hits = [0] * len(roster)
        seen: set[bytes] = set()
        results = {}
        for ordinal in (3, 4):
            counts = Counts()
            for i, (person, owner) in enumerate(zip(data.PEOPLE, roster, strict=True)):
                probe = holdout.capture(model, adjustment, person, ordinal)
                if owner is None:
                    counts.not_enrolled += 1
                elif probe is None:
                    counts.unusable += 1
                elif _prove(owner, probe, seen):
                    counts.verified += 1
                    hits[i] += 1
                else:
                    counts.denied += 1
            results[str(ordinal)] = asdict(counts)
    return {
        "mode": "replay",
        "scope": "Temporary LocalVault files, one MemoryKeyStore per enrollment. Genuine only.",
        "source_dataset": "OpenNeuro ds004148",
        "external_dataset": "OpenNeuro ds007176 v1.0.2",
        "model": "JointEncoder",
        "training_subjects": 32,
        "site_development_subjects": len(longterm.PEOPLE),
        "evaluation_subjects": len(roster),
        "ridge_in_mean_eigenvalues": holdout.RIDGE,
        "fixed_helper_cutoff": holdout.CUTOFF,
        "max_consecutive_failures": MAX_FAILURES,
        "enrollment_visit_ordinals": [1, 2],
        "reopen_visit_ordinals": [3, 4],
        "enrolled": len(roster) - roster.count(None),
        "enrollment_unusable": unusable,
        "enrollment_gate_failures": roster.count(None) - unusable,
        "by_visit_ordinal": results,
        "verified_both_returns": hits.count(2),
        "genuine_verified_including_failed_enrollments": sum(hits),
        "genuine_opportunities_including_failed_enrollments": 2 * len(roster),
        "storage_failures": 0,  # Any storage failure aborts before publishing a result.
    }


def main() -> None:
    payload = json.dumps(report(), indent=2, allow_nan=False) + "\n"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
