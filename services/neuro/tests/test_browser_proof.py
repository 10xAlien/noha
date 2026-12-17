"""Offline interoperability checks using disposable software keys and a stub browser."""

import json
from base64 import b64decode, b64encode, urlsafe_b64encode
from hashlib import sha256
from subprocess import CompletedProcess
from unittest.mock import Mock

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from noha.boundary import digest

from scripts import browser_proof as proof

FIRST = digest(2, guarded=True, owner_nonce=103)
SECOND = digest(2, guarded=True, owner_nonce=104)
AUTH = sha256(b"localhost").digest() + bytes([5, 0, 0, 0, 1])


def client(challenge: bytes = FIRST) -> bytes:
    data = {
        "crossOrigin": False,
        "origin": "http://localhost:3000",
        "type": "webauthn.get",
        "challenge": urlsafe_b64encode(challenge).rstrip(b"=").decode(),
    }
    return json.dumps(data, separators=(",", ":")).encode()


def assertion(data: bytes, auth: bytes = AUTH) -> dict[str, str]:
    key = ec.generate_private_key(ec.SECP256R1())
    signature = key.sign(auth + sha256(data).digest(), ec.ECDSA(hashes.SHA256()))
    return {
        "publicKey": b64encode(
            key.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
        ).decode(),
        "signature": b64encode(signature).decode(),
        "authenticatorData": b64encode(auth).decode(),
        "clientData": b64encode(data).decode(),
    }


def test_owner_nonce_identifies_only_the_guarded_high_value_route():
    assert len({FIRST, SECOND, digest(0, guarded=True), digest(4, guarded=True)}) == 4
    assert FIRST != digest(2, guarded=True, owner_nonce=2**63 - 1)
    for nonce in (-1, 0, 101, 102, 2**63, True, 103.0, None):
        with pytest.raises(ValueError):
            digest(2, guarded=True, owner_nonce=nonce)
    for guarded, rule in ((False, 2), (True, 0), (True, 4), (False, 1)):
        with pytest.raises(ValueError):
            digest(rule, guarded=guarded, owner_nonce=103)
    for wrong in (SECOND, FIRST[:-1], FIRST + b"x"):
        with pytest.raises(ValueError):
            proof.encode(assertion(client()), wrong)
    for wrong_length in (FIRST[:-1], FIRST + b"x"):
        with pytest.raises(ValueError):
            proof.encode(assertion(client(wrong_length)), wrong_length)


@pytest.mark.parametrize("flags", [0x05, 0x0D, 0x1D])
def test_wire_preserves_original_data_and_normalizes_either_s(flags):
    data = (client()[:-1] + b',"other_keys_can_be_added_here":"chromium"}').ljust(1024)
    auth = AUTH[:32] + bytes([flags]) + AUTH[33:]
    raw = assertion(data, auth)
    r, s = decode_dss_signature(b64decode(raw["signature"]))
    order = ec.SECP256R1().group_order
    encodings = []
    for scalar in (s, order - s):
        raw["signature"] = b64encode(encode_dss_signature(r, scalar)).decode()
        encodings.append(proof.encode(raw, FIRST))
    wire, other = encodings
    assert wire == other
    assert wire[129:] == auth + len(data).to_bytes(2, "big") + data
    key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), wire[:65])
    low = int.from_bytes(wire[97:129], "big")
    assert 0 < low <= order // 2
    key.verify(
        encode_dss_signature(int.from_bytes(wire[65:97], "big"), low),
        auth + sha256(data).digest(),
        ec.ECDSA(hashes.SHA256()),
    )


def test_signed_policy_failures_match_guarded_wasm():
    data = client()
    for invalid in (
        data.replace(b"localhost", b"127.0.0.1"),
        data.replace(b"3000", b"3001"),
        data.replace(b"webauthn.get", b"webauthn.create"),
        data.replace(b"false", b"true"),
        data.replace(b"false", b"0"),
        data.replace(b'"crossOrigin":false,', b""),
        data.replace(b'{"crossOrigin"', b'{"crossOrigin":true,"crossOrigin"'),
        data.replace(b'"origin"', rb'"\u006frigin"'),
        data[:-1] + b',"topOrigin":"http://localhost:3000"}',
        data[:-1] + b',"other_keys_can_be_added_here":null}',
        data[:-1] + b',"unexpected":true}',
        data[:-2] + b'="}',
        data + b"\n",
        data + b" {}",
        data.ljust(1025),
    ):
        with pytest.raises(ValueError):
            proof.encode(assertion(invalid), FIRST)
    with pytest.raises(TypeError):
        proof.encode(assertion(b"[]"), FIRST)
    for invalid in (AUTH[:-1], AUTH + b"x", bytes(32) + AUTH[32:]):
        with pytest.raises(ValueError):
            proof.encode(assertion(data, invalid), FIRST)
    for flags in (0, 1, 4, 7, 0x15, 0x25, 0x45, 0x85):
        with pytest.raises(ValueError):
            proof.encode(assertion(data, AUTH[:32] + bytes([flags]) + AUTH[33:]), FIRST)


def test_signature_covers_exact_client_and_authenticator_bytes():
    data = client()
    raw = assertion(data)
    for changes in (
        {"authenticatorData": b64encode(AUTH[:-1] + b"\x02").decode()},
        {"clientData": b64encode(data + b" ").decode()},
        {"publicKey": assertion(data)["publicKey"]},
        {"signature": b64encode(b"broken DER").decode()},
    ):
        with pytest.raises(InvalidSignature):
            proof.encode(raw | changes, FIRST)


def test_batch_binds_each_response_to_its_frame(monkeypatch):
    frames = [bytes(6184) + nonce.to_bytes(8, "big") for nonce in (103, 104)]
    items = [assertion(client(FIRST)), assertion(client(SECOND))]
    result = CompletedProcess([], 0, json.dumps(items).encode(), b"")
    runner = Mock(return_value=result)
    monkeypatch.setattr(proof.subprocess, "run", runner)
    for invalid in ([], [frames[0][1:]], [frames[0]] * 2, [bytes(6192)], frames * 9):
        with pytest.raises(ValueError):
            proof.attach(invalid)
    runner.assert_not_called()
    assert proof.attach(frames) == [
        frames[0] + proof.encode(items[0], FIRST),
        frames[1] + proof.encode(items[1], SECOND),
    ]
    assert json.loads(runner.call_args.kwargs["input"]) == [FIRST.hex(), SECOND.hex()]
    for bad in (
        items[::-1],
        items[:1],
        items * 2,
        [{}, items[1]],
        [items[0] | {"signature": "!"}, items[1]],
    ):
        result.stdout = json.dumps(bad).encode()
        with pytest.raises(ValueError):
            proof.attach(frames)
    for bad in ({}, [None, items[1]], [items[0] | {"signature": None}, items[1]]):
        result.stdout = json.dumps(bad).encode()
        with pytest.raises(TypeError):
            proof.attach(frames)
    result.stdout = b'[{"signature":"a","signature":"b"},{}]'
    with pytest.raises(ValueError, match="Duplicate"):
        proof.attach(frames)
    result.returncode = 1
    with pytest.raises(RuntimeError):
        proof.attach(frames)
