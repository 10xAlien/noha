"""Convert disposable, browser-produced ES256 assertions for the isolated host."""

import json
import subprocess
from base64 import b64decode, urlsafe_b64encode
from hashlib import sha256
from pathlib import Path
from typing import cast

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    load_der_public_key,
)
from noha.boundary import digest

P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
BROWSER = Path(__file__).with_name("virtual-passkey.mjs")
# Commitment, ML-DSA-44 key, two signatures and a positive i64 nonce.
FRAME_SIZE = 32 + 1312 + 2 * 2420 + 8
ASSERTION_FIELDS = frozenset({"publicKey", "signature", "authenticatorData", "clientData"})
EXTRA = "other_keys_can_be_added_here"
CLIENT_FIELDS = frozenset({"type", "origin", "crossOrigin", "challenge", EXTRA})


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate WebAuthn JSON member")
    return data


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError("Expected a WebAuthn JSON object")
    return cast(dict[str, object], value)


def _check_client(client: bytes, challenge: bytes) -> None:
    # Mirror the guarded Wasm profile, including Chromium's optional extra string.
    if (
        len(challenge) != 32
        or not 1 <= len(client) <= 1024
        or b"\\" in client
        or any(b < 32 or b == 127 for b in client)
    ):
        raise ValueError("Invalid WebAuthn client data")
    data = _object(json.loads(client.decode("utf-8"), object_pairs_hook=_unique))
    if (
        not data.keys() <= CLIENT_FIELDS
        or not isinstance(data.get(EXTRA, ""), str)
        or data.get("type") != "webauthn.get"
        or data.get("origin") != "http://localhost:3000"
        or data.get("crossOrigin") is not False
        or data.get("challenge") != urlsafe_b64encode(challenge).rstrip(b"=").decode()
    ):
        raise ValueError("Assertion is for a different local authorization")


def encode(raw: object, challenge: bytes) -> bytes:
    """Preserve the signed bytes and convert only the public key and signature formats."""
    fields = _object(raw)
    if fields.keys() != ASSERTION_FIELDS:
        raise ValueError("Invalid virtual authenticator response")

    def decode(name: str) -> bytes:
        value = fields[name]
        if not isinstance(value, str):
            raise TypeError("Expected a base64 string")
        return b64decode(value, validate=True)

    key = load_der_public_key(decode("publicKey"))
    if not isinstance(key, ec.EllipticCurvePublicKey) or not isinstance(
        key.curve, ec.SECP256R1
    ):
        raise TypeError("Expected an ES256 public key")
    signed = decode("signature")
    auth = decode("authenticatorData")
    client = decode("clientData")
    if (
        len(auth) != 37
        or auth[:32] != sha256(b"localhost").digest()
        or auth[32] not in (0x05, 0x0D, 0x1D)
    ):
        raise ValueError("Invalid virtual authenticator response")
    _check_client(client, challenge)
    key.verify(signed, auth + sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(signed)
    # Soroban's P-256 primitive requires a canonical low-S compact signature.
    canonical = r.to_bytes(32, "big") + min(s, P256_ORDER - s).to_bytes(32, "big")
    return (
        key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        + canonical
        + auth
        + len(client).to_bytes(2, "big")
        + client
    )


def attach(frames: list[bytes]) -> list[bytes]:
    """Only the 32-byte challenges go to the ephemeral browser. No signing secrets."""
    if not 1 <= len(frames) <= 16 or any(len(frame) != FRAME_SIZE for frame in frames):
        raise ValueError("Invalid virtual authenticator request")
    requests = [
        digest(2, guarded=True, owner_nonce=int.from_bytes(frame[-8:], "big"))
        for frame in frames
    ]
    if len(set(requests)) != len(requests):
        raise ValueError("Duplicate virtual authenticator challenge")
    result = subprocess.run(
        ["node", BROWSER],
        input=json.dumps([r.hex() for r in requests]).encode(),
        capture_output=True,
        timeout=90,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            "Virtual authenticator failed. Use corepack pnpm exec playwright install chromium "
            "or select an installed Chrome with NOHA_BROWSER=chrome."
        )
    result_data = json.loads(result.stdout.decode("utf-8"), object_pairs_hook=_unique)
    if not isinstance(result_data, list):
        raise TypeError("Expected a list of virtual authenticator responses")
    responses = cast(list[object], result_data)
    if len(responses) != len(requests):
        raise ValueError("Expected one virtual authenticator response per challenge")
    return [
        frame + encode(item, challenge)
        for frame, item, challenge in zip(frames, responses, requests, strict=True)
    ]
