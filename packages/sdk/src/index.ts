import { Address, authorizeEntry, hash, Networks, StrKey, xdr } from "@stellar/stellar-sdk";

export interface SignedDigest {
  publicKey: Uint8Array;
  signature: Uint8Array;
}

export interface NeuralSigner {
  verifier: string;
  commitment: Uint8Array;
  /** The engine must check the approved intent and digest before signing. */
  sign: (digest: Uint8Array, context: "noha:auth:v1") => Promise<SignedDigest>;
}

const sc = xdr.ScVal;

function contract(address: string) {
  if (!StrKey.isValidContract(address)) throw Error("Expected a contract address");
  return Address.fromString(address).toScVal();
}

function field(name: string, val: xdr.ScVal) {
  return new xdr.ScMapEntry({ key: sc.scvSymbol(name), val });
}

function ruleVector(ids: readonly number[]) {
  if (!ids.length || ids.some((id) => !Number.isInteger(id) || id < 0 || id > 0xffffffff)) {
    throw Error("Expected unsigned 32-bit context rule IDs");
  }
  return sc.scvVec(ids.map((id) => sc.scvU32(id)));
}

/** Bind the host payload to the account and ordered rule choices, per OpenZeppelin v0.8. */
export function authDigest(
  account: string,
  payload: Uint8Array,
  ids: readonly number[],
): Uint8Array {
  if (payload.length !== 32) throw Error("Expected a 32-byte host payload");
  return hash(
    sc
      .scvMap([
        field("account", contract(account)),
        field("context_rule_ids", ruleVector(ids)),
        field("signature_payload", sc.scvBytes(payload)),
      ])
      .toXdr(),
  );
}

/** Signature data travels as opaque bytes containing an XDR-encoded struct. */
export function signatureData({ publicKey, signature }: SignedDigest) {
  if (
    !(
      (publicKey.length === 1312 && signature.length === 2420) ||
      (publicKey.length === 1952 && signature.length === 3309)
    )
  )
    throw Error("Mismatched ML-DSA lengths");
  return sc
    .scvMap([
      field("public_key", sc.scvBytes(publicKey)),
      field("signature", sc.scvBytes(signature)),
    ])
    .toXdr();
}

/** Encode only the single external signer supported by the first account. */
export function authPayload(verifier: string, signed: SignedDigest, ids: readonly number[]) {
  const key = sc.scvVec([
    sc.scvSymbol("External"),
    contract(verifier),
    sc.scvBytes(hash(signed.publicKey)),
  ]);
  const val = sc.scvBytes(signatureData(signed));
  return sc.scvMap([
    field("context_rule_ids", ruleVector(ids)),
    field("signers", sc.scvMap([new xdr.ScMapEntry({ key, val })])),
  ]);
}

/** Preserve the simulated invocation and nonce. Only direct testnet V2 credentials qualify. */
export async function authorizeTestnet(
  entry: xdr.SorobanAuthorizationEntry,
  account: string,
  ruleId: number,
  expires: number,
  signer: NeuralSigner,
) {
  if (
    entry.credentials.type !== "sorobanCredentialsAddressV2" ||
    Address.fromScAddress(entry.credentials.addressV2.address).toString() !== account ||
    entry.rootInvocation.subInvocations.length ||
    entry.rootInvocation.function.type !== "sorobanAuthorizedFunctionTypeContractFn"
  ) {
    throw Error("Expected one address-bound contract invocation for this account");
  }
  if (!Number.isInteger(expires) || expires < 1 || expires > 0xffffffff)
    throw Error("Invalid expiration ledger");
  const verifier = signer.verifier;
  contract(verifier);
  const commitment = Uint8Array.from(signer.commitment);
  return authorizeEntry(
    entry,
    async (_, payload) => {
      const digest = authDigest(account, payload, [ruleId]);
      const signed = await signer.sign(digest, "noha:auth:v1");
      const key = hash(signed.publicKey);
      if (commitment.length !== 32 || !key.every((b, i) => b === commitment[i]))
        throw Error("Unexpected neural key");
      return { signatureScVal: authPayload(verifier, signed, [ruleId]) };
    },
    expires,
    Networks.TESTNET,
    account,
  );
}
