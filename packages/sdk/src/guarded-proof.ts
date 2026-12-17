/** Disposable software factors for the separate Guarded testnet exercise. No EEG or hardware keys. */
import { createPublicKey, generateKeyPairSync, sign, verify } from "node:crypto";
import { hash, Keypair, scValToNative, xdr } from "@stellar/stellar-sdk";
import { signatureData } from "./index.ts";

export type Rule = 0 | 2 | 3 | 4 | 8;
export interface PublicFactors {
  commitment: string;
  owner: string;
  agent: string;
  guardian: string;
}

export function hex(data: Uint8Array) {
  return Buffer.from(data).toString("hex");
}

export function struct(fields: Record<string, xdr.ScVal>) {
  return xdr.ScVal.scvMap(
    Object.keys(fields)
      .sort()
      .map(
        (key) =>
          new xdr.ScMapEntry({
            key: xdr.ScVal.scvSymbol(key),
            val: fields[key] as xdr.ScVal,
          }),
      ),
  );
}

const context = Buffer.from("noha:auth:v1");
const order = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551n;
const bytes = (value: Uint8Array) => xdr.ScVal.scvBytes(value);
const auth = Buffer.concat([hash(Buffer.from("localhost")), Buffer.from([5, 0, 0, 0, 1])]);

function ownerRequest(digest: Uint8Array) {
  const client = Buffer.from(
    JSON.stringify({
      type: "webauthn.get",
      challenge: Buffer.from(digest).toString("base64url"),
      origin: "http://localhost:3000",
      crossOrigin: false,
    }),
  );
  return {
    input: Buffer.concat([auth, hash(client)]),
    encode: (signature: Uint8Array) =>
      struct({
        authenticator_data: bytes(auth),
        client_data: bytes(client),
        signature: bytes(signature),
      }).toXdr(),
  };
}

// For this run every escalated call also crosses the everyday limit.
function required(rule: Rule) {
  return {
    agent: rule === 3 || rule === 4,
    guardian: rule === 8,
    neural: rule === 0 || rule === 2 || rule === 4,
    owner: rule === 2 || rule === 4 || rule === 8,
  };
}

export function disposableFactors() {
  const neural = generateKeyPairSync("ml-dsa-44");
  const owner = generateKeyPairSync("ec", { namedCurve: "prime256v1" });
  const agent = Keypair.random();
  const guardian = Keypair.random();
  const publicKey = neural.publicKey.export({ format: "raw-public" });
  const keys: PublicFactors = {
    commitment: hex(hash(publicKey)),
    owner: hex(owner.publicKey.export({ format: "raw-public" })),
    agent: agent.publicKey(),
    guardian: guardian.publicKey(),
  };
  function assertion(digest: Uint8Array) {
    const { input, encode } = ownerRequest(digest);
    const signature = sign("sha256", input, { key: owner.privateKey, dsaEncoding: "ieee-p1363" });
    const s = BigInt(`0x${hex(signature.subarray(32))}`);
    if (s > order / 2n)
      signature.set(Buffer.from((order - s).toString(16).padStart(64, "0"), "hex"), 32);
    return encode(signature);
  }
  return {
    keys,
    proof(rule: Rule, digest: Uint8Array) {
      if (digest.length !== 32) throw Error("Expected a 32-byte digest");
      const needed = required(rule);
      const empty = xdr.ScVal.scvVoid();
      return struct({
        agent: needed.agent ? bytes(agent.sign(digest)) : empty,
        guardian: needed.guardian ? bytes(guardian.sign(digest)) : empty,
        neural: needed.neural
          ? bytes(
              signatureData({
                publicKey,
                signature: sign(null, digest, { key: neural.privateKey, context }),
              }),
            )
          : empty,
        owner: needed.owner ? bytes(assertion(digest)) : empty,
        rule: xdr.ScVal.scvU32(rule),
      });
    },
  };
}

/** Verify the exact Soroban Proof layout and every factor independently of the payer signature. */
export function verifyGuarded(
  keys: PublicFactors,
  rule: Rule,
  digest: Uint8Array,
  proof: xdr.ScVal,
) {
  const decoded = scValToNative(proof);
  const wanted = required(rule);
  const canonical: Record<string, xdr.ScVal> = { rule: xdr.ScVal.scvU32(rule) };
  for (const name of ["agent", "guardian", "neural", "owner"] as const) {
    const raw = decoded[name];
    if (!wanted[name]) {
      canonical[name] = xdr.ScVal.scvVoid();
      continue;
    }
    if (!(raw instanceof Uint8Array)) throw Error("Missing guarded proof");
    canonical[name] = bytes(raw);
    if (name === "agent" || name === "guardian") {
      if (!Keypair.fromPublicKey(keys[name]).verify(digest, raw))
        throw Error("Invalid Ed25519 proof");
    } else if (name === "neural") {
      const { public_key: publicKey, signature } = scValToNative(xdr.ScVal.fromXdr(raw));
      const key = createPublicKey({
        key: publicKey,
        format: "raw-public",
        asymmetricKeyType: "ml-dsa-44",
      });
      if (
        hex(hash(publicKey)) !== keys.commitment ||
        hex(signatureData({ publicKey, signature })) !== hex(raw) ||
        !verify(null, digest, { key, context }, signature)
      )
        throw Error("Invalid ML-DSA-44 proof");
    } else {
      const { signature } = scValToNative(xdr.ScVal.fromXdr(raw));
      const { input, encode } = ownerRequest(digest);
      const key = createPublicKey({
        key: Buffer.from(keys.owner, "hex"),
        format: "raw-public",
        asymmetricKeyType: "ec",
        namedCurve: "prime256v1",
      });
      if (
        signature.length !== 64 ||
        BigInt(`0x${hex(signature.subarray(32))}`) > order / 2n ||
        hex(encode(signature)) !== hex(raw) ||
        !verify("sha256", input, { key, dsaEncoding: "ieee-p1363" }, signature)
      )
        throw Error("Invalid software owner proof");
    }
  }
  if (!proof.equals(struct(canonical))) throw Error("Unexpected rule or factors");
}
