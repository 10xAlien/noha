"""Exercise the offline receipt verifier with one synthetic authorization."""

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PrivateKey

from scripts.verify_receipts import Proof, verify


@pytest.fixture
def payment() -> Proof:
    # Public digest from @stellar/stellar-sdk 17.5.0. The signing key is disposable.
    digest = "8ff1775a5f9901ea840083584e8142546894db99723a923b8babad8d06d3c30f"
    key = MLDSA44PrivateKey.generate()
    return {
        "wallet": "CAAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQC526",
        "payer": "GABAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEJXA",
        "recipient": "GABAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEJXA",
        "amount": "1.00",
        "step": "payment",
        "nonce": "-1234567890123456789",
        "expires": 6287351,
        "rule": 1,
        "digest": digest,
        "publicKey": key.public_key().public_bytes_raw().hex(),
        "signature": key.sign(bytes.fromhex(digest), b"noha:auth:v1").hex(),
    }


def test_expired_presence_still_requires_valid_signature(payment: Proof) -> None:
    verify(payment)
    payment["step"] = "expired"
    verify(payment)
    payment["signature"] = "00" * 2420
    with pytest.raises(InvalidSignature):
        verify(payment)


def test_only_expected_invalid_signature_is_accepted(payment: Proof) -> None:
    payment["step"] = "invalidSignature"
    with pytest.raises(ValueError):
        verify(payment)
    signature = bytearray.fromhex(payment["signature"])
    signature[0] ^= 1
    payment["signature"] = signature.hex()
    verify(payment)
    signature[1] ^= 1
    payment["signature"] = signature.hex()
    with pytest.raises(InvalidSignature):
        verify(payment)


def test_mislabeled_authorization_rejected(payment: Proof) -> None:
    with pytest.raises(ValueError):
        verify({**payment, "amount": "0.99"})
    with pytest.raises(ValueError):
        verify({**payment, "nonce": "1"})
    with pytest.raises(ValueError):
        verify({**payment, "step": "heartbeat"})
    with pytest.raises(ValueError):
        verify({**payment, "rule": 0})
