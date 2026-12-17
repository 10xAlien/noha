"""Reconstruct the two allowed testnet authorizations offline, independently of the client."""

import json
import os
import re
from hashlib import sha256
from pathlib import Path

from stellar_sdk import Address, Asset, Network, StrKey, scval, xdr

from .protocol import TESTNET_AMOUNT

# Pin the reviewed deployment. Clients cannot select a different presence contract.
PRESENCE = "CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4"
TEST_XLM = Asset.native().contract_id(Network.TESTNET_NETWORK_PASSPHRASE)
_NETWORK_ID = Network.testnet_network().network_id()


def presence_contract() -> str:
    """Use the active release, with a fixed historical pin for archived proofs."""
    if os.getenv("NOHA_ARCHIVE") == "1":
        return PRESENCE
    root = Path(__file__).resolve().parents[3]
    source = ".noha" if os.getenv("NOHA_DEMO") == "1" else "deployments"
    data = json.loads((root / source / "testnet.json").read_bytes())
    entry = data["contracts"]["presence"]
    code = (root / "contracts/release/presence_policy.wasm").read_bytes()
    address = entry["contractId"]
    if (
        data["network"] != "testnet"
        or entry["wasmHash"] != sha256(code).hexdigest()
        or not isinstance(address, str)
        or not StrKey.is_valid_contract(address)
    ):
        raise ValueError("Expected the verified testnet presence contract")
    return address


def testnet_digest(
    wallet: str,
    payer: str,
    rule: int,
    nonce: int,
    expires: int,
    *,
    recipient: str | None = None,
    amount: str = "1.00",
) -> bytes:
    """Return the 32-byte OZ digest for one direct invocation on the demo account.

    The caller pins the approved pair, controls call order and checks ledger freshness.
    Only the transfer binds the amount and recipient. The default returns one XLM to the payer.
    """
    if type(wallet) is not str or not StrKey.is_valid_contract(wallet):
        raise ValueError("Expected a contract wallet")
    if type(payer) is not str or not StrKey.is_valid_ed25519_public_key(payer):
        raise ValueError("Expected a classic fee payer")
    target = payer if recipient is None else recipient
    if type(target) is not str or not StrKey.is_valid_ed25519_public_key(target):
        raise ValueError("Expected a classic destination")
    if type(amount) is not str or not re.fullmatch(TESTNET_AMOUNT, amount):
        raise ValueError("Expected 0.01 to 1.00 test XLM")
    stroops = int(amount.replace(".", "")) * 100_000
    if type(rule) is not int or rule not in (0, 1):
        raise ValueError("Unsupported testnet rule")
    if type(nonce) is not int or not -(2**63) <= nonce < 2**63:
        raise ValueError("Expected a signed 64-bit nonce")
    if type(expires) is not int or not 1 <= expires < 2**32:
        raise ValueError("Expected a positive 32-bit expiration ledger")

    account = Address(wallet)
    source = scval.to_address(account)
    if rule == 0:
        call = xdr.InvokeContractArgs(
            Address(presence_contract()).to_xdr_sc_address(),
            xdr.SCSymbol(b"heartbeat"),
            [source, scval.to_uint32(1)],  # refresh the everyday spending rule
        )
    else:
        call = xdr.InvokeContractArgs(
            Address(TEST_XLM).to_xdr_sc_address(),
            xdr.SCSymbol(b"transfer"),
            [source, scval.to_address(target), scval.to_int128(stroops)],
        )

    return authorization_digest(_NETWORK_ID, account, call, rule, nonce, expires)


def authorization_digest(
    network_id: bytes,
    account: Address,
    call: xdr.InvokeContractArgs,
    rule: int,
    nonce: int,
    expires: int,
) -> bytes:
    """Encode one direct AddressV2 call and its OpenZeppelin context-rule binding."""
    source = scval.to_address(account)
    invocation = xdr.SorobanAuthorizedInvocation(
        function=xdr.SorobanAuthorizedFunction(
            xdr.SorobanAuthorizedFunctionType.SOROBAN_AUTHORIZED_FUNCTION_TYPE_CONTRACT_FN,
            contract_fn=call,
        ),
        sub_invocations=[],
    )
    preimage = xdr.HashIDPreimage(
        xdr.EnvelopeType.ENVELOPE_TYPE_SOROBAN_AUTHORIZATION_WITH_ADDRESS,
        soroban_authorization_with_address=xdr.HashIDPreimageSorobanAuthorizationWithAddress(
            network_id=xdr.Hash(network_id),
            nonce=xdr.Int64(nonce),
            signature_expiration_ledger=xdr.Uint32(expires),
            address=account.to_xdr_sc_address(),
            invocation=invocation,
        ),
    )
    payload = sha256(preimage.to_xdr_bytes()).digest()
    # Canonical Soroban struct field order. Rule IDs are u32 values, even for a single call.
    digest_input = scval.to_map(
        {
            scval.to_symbol("account"): source,
            scval.to_symbol("context_rule_ids"): scval.to_vec([scval.to_uint32(rule)]),
            scval.to_symbol("signature_payload"): scval.to_bytes(payload),
        }
    )
    return sha256(digest_input.to_xdr_bytes()).digest()
