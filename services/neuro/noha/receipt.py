"""Create and independently check signed local wallet instructions."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from typing import Literal

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from pydantic import Field, model_validator

from . import protocol as p
from .passkey import Assertion
from .vault.signing import CONTEXT, Signature

type Kind = Literal["unlock", "reissue", "transfer", "agent"]
DOMAIN = b"noha/local-eeg-authorization/v1\x00"


class Instruction(p.Wire):
    scope: Literal["offline-eeg-v1"] = "offline-eeg-v1"
    kind: Kind
    commitment: str = Field(pattern="^[a-f0-9]{64}$")
    nonce: str = Field(default_factory=lambda: token_hex(32), pattern="^[a-f0-9]{64}$")
    at: p.Timestamp
    minute: int = Field(ge=1, le=5)
    asset: Literal["XLM"] | None = None
    stroops: p.Positive | None = None
    recipient: str | None = None
    order: str | None = None
    unlock: str | None = None
    expires: p.Timestamp | None = None
    guarded: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")
    factor: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def check_scope(self) -> "Instruction":
        values = (self.asset, self.stroops, self.recipient, self.unlock, self.expires)
        if self.kind in ("transfer", "agent"):
            if not all(values) or self.expires is None or self.at > self.expires:
                raise ValueError("Incomplete or expired payment")
        elif any(v is not None for v in values):
            raise ValueError("Unexpected payment fields")
        if (self.kind == "agent") != bool(self.order):
            raise ValueError("Incorrect agent order")
        return self

    def digest(self) -> bytes:
        fields = self.model_dump()
        if self.guarded is None:
            fields.pop("guarded")
        if self.factor is None:
            fields.pop("factor")
        raw = json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("ascii")
        return sha256(DOMAIN + raw).digest()

    def challenge(self) -> bytes:
        if self.guarded is None:
            return self.digest()
        from .guarded_local import challenge

        return challenge(self)


class Receipt(p.Wire):
    instruction: Instruction
    passkey: Assertion | None = None
    publicKey: str = Field(pattern="^[a-f0-9]{2624}$")
    signature: str = Field(pattern="^[a-f0-9]{4840}$")
    digest: str = Field(pattern="^[a-f0-9]{64}$")

    @classmethod
    def from_signature(
        cls, instruction: Instruction, proof: Signature, assertion: Assertion | None = None
    ) -> "Receipt":
        return cls(
            instruction=instruction,
            passkey=assertion,
            publicKey=proof.public_key.hex(),
            signature=proof.signature.hex(),
            digest=instruction.digest().hex(),
        )

    def verify(self, expected: str) -> p.LocalProof:
        key = bytes.fromhex(self.publicKey)
        signature = bytes.fromhex(self.signature)
        order = self.instruction
        digest = order.digest()
        if sha256(key).hexdigest() != expected or order.commitment != expected:
            raise ValueError("Signer mismatch")
        if self.digest != digest.hex():
            raise ValueError("Instruction mismatch")
        MLDSA44PublicKey.from_public_bytes(key).verify(signature, digest, CONTEXT)
        if order.factor is not None:
            if not self.passkey:
                raise ValueError("Missing passkey assertion")
            self.passkey.verify(order.factor, order.challenge())
        elif self.passkey:
            raise ValueError("Unexpected passkey assertion")
        return p.LocalProof(
            id=self.digest,
            digest=self.digest,
            kind=order.kind,
            commitment=expected,
            signatureHash=sha256(signature).hexdigest(),
            minute=order.minute,
            at=order.at,
            passkey=bool(self.passkey),
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--commitment", help="Expected signer copied from enrollment")
    args = parser.parse_args()
    raw = args.receipt.read_bytes()
    if json.loads(raw)["instruction"].get("scope") == "offline-headset-v2":
        from .live_payment import LiveReceipt

        live = LiveReceipt.model_validate_json(raw)
        signer = live.instruction.commitment if args.commitment is None else args.commitment
        live.verify(signer)
        print(f"Verified local ML-DSA-44 headset transfer · digest {live.digest}")
        print("Signer", signer, "(pinned)" if args.commitment else "(self-contained)")
        print(live.instruction.model_dump_json(indent=2))
        return
    proof = Receipt.model_validate_json(raw)
    summary = proof.verify(
        proof.instruction.commitment if args.commitment is None else args.commitment
    )
    print(f"Verified local ML-DSA-44 {summary.kind} · digest {summary.digest}")
    if summary.passkey:
        print("Verified WebAuthn assertion for the same instruction")
    print("Signer", summary.commitment, "(pinned)" if args.commitment else "(self-contained)")
    print(proof.instruction.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main()
