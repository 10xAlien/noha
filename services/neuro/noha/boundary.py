"""Fixed offline authorizations. Only public proof bytes leave the engine."""

from hashlib import sha256

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PublicKey
from stellar_sdk import Address, Asset, StrKey, scval, xdr

from .encoder import Matrix
from .intent import authorization_digest
from .vault.gate import Credential
from .vault.signing import CONTEXT, Signature

NETWORK = "Noha isolated local proof v1"


def _address(n: int) -> Address:
    return Address(StrKey.encode_contract(bytes([n]) * 32))


def digest(rule: int, *, guarded: bool = False, owner_nonce: int | None = None) -> bytes:
    """Only the two local networks and their fixed heartbeat or transfer are available."""
    wallet = _address(4)
    source = scval.to_address(wallet)
    network = "Noha isolated agent v1" if guarded else NETWORK
    if owner_nonce is not None and (
        not guarded
        or rule != 2
        or type(owner_nonce) is not int
        or not 102 < owner_nonce < 2**63
    ):
        raise ValueError("Unexpected owner proof")
    if rule == 0:
        call = xdr.InvokeContractArgs(
            (wallet if guarded else _address(2)).to_xdr_sc_address(),
            xdr.SCSymbol(b"heartbeat"),
            [] if guarded else [source, scval.to_uint32(1)],
        )
    elif rule == (4 if guarded else 1) or owner_nonce is not None:
        # Private testutils asset, first issuer address generated in the empty host.
        issuer = StrKey.encode_ed25519_public_key((1).to_bytes(32, "big"))
        asset = Address(Asset("aaa", issuer).contract_id(network))
        call = xdr.InvokeContractArgs(
            asset.to_xdr_sc_address(),
            xdr.SCSymbol(b"transfer"),
            [
                source,
                scval.to_address(_address(5)),
                scval.to_int128(150 if owner_nonce is not None else (15 if guarded else 10)),
            ],
        )
    else:
        raise ValueError("Unsupported proof rule")
    return authorization_digest(
        sha256(network.encode()).digest(),
        wallet,
        call,
        rule,
        owner_nonce or (101 if rule == 0 else 102),
        1100,
    )


def authorize(
    record: Credential,
    device: bytes,
    probe: Matrix,
    rule: int,
    *,
    guarded: bool = False,
    owner_nonce: int | None = None,
) -> Signature:
    """Return one verified local heartbeat, payment or agent approval."""
    message = digest(rule, guarded=guarded, owner_nonce=owner_nonce)
    signed = record.sign(probe, device, message)
    if signed.commitment != record.commitment:
        raise RuntimeError("Signature does not match the enrolled signer")
    MLDSA44PublicKey.from_public_bytes(signed.public_key).verify(
        signed.signature, message, CONTEXT
    )
    return signed


def public_frame(commitment: bytes, heartbeat: Signature, payment: Signature) -> bytes:
    """Bind both signatures to the same commitment, including after a device change."""
    if heartbeat.commitment != commitment or payment.public_key != heartbeat.public_key:
        raise ValueError("Unexpected signer")
    if (
        len(payment.public_key) != 1312
        or len(heartbeat.signature) != 2420
        or len(payment.signature) != 2420
    ):
        raise ValueError("Unexpected signature dimensions")
    return commitment + payment.public_key + heartbeat.signature + payment.signature
