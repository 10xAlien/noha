"""Offline BCH recovery for two held-out cohorts. No liveness or ledger operations."""

import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes

import numpy as np
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from noha.encoder import MODEL, SAMPLE_RATE, Encoder, Matrix
from noha.matching import ENROLL, PROBE, MatchingModel, matches, usable
from noha.vault.gate import Credential, UnlockError
from noha.vault.projection import Profile
from noha.vault.signing import CONTEXT

from data import visits
from ml.eval.visits import HELD_OUT as VISIT_TEST
from ml.train.metric import HELD_OUT as EEG_TEST
from ml.train.metric import cohort

OUTPUT = Path(__file__).parents[1] / "metrics" / "recovery.json"
BLOCKS = ENROLL // PROBE


@dataclass
class Counts:
    """Keep paired decisions in the same denominator without saving individual outcomes."""

    trials: int = 0
    attempted: int = 0
    matched: int = 0
    recovered: int = 0
    combined: int = 0

    def add(self, matched: bool, recovered: bool | None) -> None:
        """A failed probe embedding stays in the denominator and cannot recover a key."""
        self.trials += 1
        self.attempted += int(recovered is not None)
        self.matched += int(matched)
        self.recovered += int(bool(recovered))
        self.combined += int(matched and bool(recovered))

    def summary(self) -> dict[str, float]:
        """Omit undefined rates when no credential could be enrolled."""
        row: dict[str, float] = {
            "trials": self.trials,
            "sign_attempts": self.attempted,
            "matched": self.matched,
            "recovered": self.recovered,
            "combined": self.combined,
        }
        if self.trials:
            row["match_rate"] = round(self.matched / self.trials, 6)
            row["recovery_rate"] = round(self.recovered / self.trials, 6)
            row["combined_rate"] = round(self.combined / self.trials, 6)
        return row


def recover_probe(credential: Credential, key: bytes, embedding: Matrix) -> bool:
    # A throwaway message has no transaction, intent or authorization attached.
    digest = sha256(b"noha/offline-recovery/v1" + token_bytes(32)).digest()
    try:
        signed = credential.sign(embedding, key, digest)
    except UnlockError:
        return False
    if signed.commitment != credential.commitment:
        raise RuntimeError("Signer differs from the enrolled commitment")
    MLDSA44PublicKey.from_public_bytes(signed.public_key).verify(
        signed.signature, digest, CONTEXT
    )
    return True


def evaluate(
    model: MatchingModel, recordings: Matrix, *, profile: Profile = "legacy"
) -> dict[str, float]:
    """Enroll once, then compare every disjoint probe against each available credential."""
    if recordings.shape[1:] != (2, 4, ENROLL * SAMPLE_RATE) or len(recordings) < 2:
        raise ValueError("Expected at least two complete pairs of one-minute recordings")
    genuine, impostor = Counts(), Counts()
    quality_failures = embedding_failures = gate_failures = enrolled = 0
    for owner, enrollment in enumerate(recordings[:, 0]):
        if not usable(enrollment):
            quality_failures += 1
            continue
        try:
            template = model.embed(enrollment)
            directions = np.stack(
                [model.embed(x) for x in np.split(enrollment, BLOCKS, axis=1)]
            )
        except (ValueError, np.linalg.LinAlgError):
            embedding_failures += 1
            continue
        device_key = token_bytes(32)
        try:
            credential = Credential.enroll(directions, device_key, profile=profile)
        except ValueError as error:
            if str(error) != "Insufficient reliable bits":
                raise
            gate_failures += 1
            continue
        enrolled += 1
        for claimant, verification in enumerate(recordings[:, 1]):
            outcomes = genuine if owner == claimant else impostor
            for probe in np.split(verification, BLOCKS, axis=1):
                matched = matches(model, template, probe)
                # Measure recovery independently even if matching rejects. Offline only.
                try:
                    embedding = model.embed(probe)
                except (ValueError, np.linalg.LinAlgError):
                    outcomes.add(matched, None)
                    continue
                outcomes.add(matched, recover_probe(credential, device_key, embedding))
        del credential, device_key

    row: dict[str, float] = {
        "enrollment_attempts": len(recordings),
        "enrolled": enrolled,
        "enrollment_failures": len(recordings) - enrolled,
        "enrollment_quality_failures": quality_failures,
        "enrollment_embedding_failures": embedding_failures,
        "enrollment_gate_failures": gate_failures,
    }
    for kind, counts in (("genuine", genuine), ("impostor", impostor)):
        for name, value in counts.summary().items():
            row[f"{kind}_{name}"] = value
    return row


def report() -> dict[str, object]:
    """Apply the same shipped projection and thresholds to both cohorts, without refits."""
    model = Encoder.load()
    measurements: dict[str, float] = {}
    for name, recordings in (
        ("eegmmidb", cohort(EEG_TEST, lambda samples: samples)),
        ("ds004148", visits.cohort(VISIT_TEST)),
    ):
        measured = evaluate(model, recordings)
        measurements.update({f"{name}_{key}": value for key, value in measured.items()})
    return {
        "mode": "replay",
        "model": "noha-metric-v1",
        "model_sha256": sha256(MODEL.read_bytes()).hexdigest(),
        "scope": "Offline signature recovery only. No liveness challenge or blockchain.",
        "gate": "Single enrollment attempt with fresh random keys and projection per subject.",
        "enrollment_seconds": ENROLL,
        "probe_seconds": PROBE,
        "blocks_per_recording": BLOCKS,
        "measurements": measurements,
    }


if __name__ == "__main__":
    results = report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(results, allow_nan=False, indent=2) + "\n")
    print(f"Saved one randomized aggregate recovery experiment to {OUTPUT.name}")
