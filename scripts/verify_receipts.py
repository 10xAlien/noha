"""Independently verify public testnet proofs extracted by packages/sdk/src/verify.mts."""

import json
import sys
from typing import TypedDict

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from noha.intent import testnet_digest

_CONTEXT = b"noha:auth:v1"


class Proof(TypedDict):
    wallet: str
    payer: str
    recipient: str
    amount: str
    rule: int
    nonce: str
    expires: int
    step: str
    digest: str
    publicKey: str
    signature: str


def verify(proof: Proof) -> None:
    if proof["step"] in {"heartbeat", "renewal"}:
        rule = 0
    elif proof["step"] in {"payment", "invalidSignature", "expired", "restored"}:
        rule = 1
    else:
        raise ValueError("Unexpected authorization step")
    digest = testnet_digest(
        proof["wallet"],
        proof["payer"],
        rule,
        int(proof["nonce"]),
        proof["expires"],
        recipient=proof["recipient"],
        amount=proof["amount"],
    )
    if proof["rule"] != rule or proof["digest"] != digest.hex():
        raise ValueError("Unexpected authorization digest")
    key = MLDSA44PublicKey.from_public_bytes(bytes.fromhex(proof["publicKey"]))
    signature = bytes.fromhex(proof["signature"])
    if proof["step"] != "invalidSignature":
        # The expired-presence control still has a valid cryptographic signature.
        key.verify(signature, digest, _CONTEXT)
        return

    try:
        key.verify(signature, digest, _CONTEXT)
    except InvalidSignature:
        # Reversing the negative control's single-bit change must restore a valid signature.
        original = bytes([signature[0] ^ 1]) + signature[1:]
        key.verify(original, digest, _CONTEXT)
        return
    raise ValueError("Unexpected valid signature in negative control")


if __name__ == "__main__":
    proofs = json.load(sys.stdin)
    if not proofs:
        sys.exit("No public authorizations to verify")
    for proof in proofs:
        verify(proof)
    print(f"Verified {len(proofs)} authorization digests and ML-DSA-44 outcomes independently")
