/** Only the isolated testnet runner can create these controls. Never use a browser signer. */
import { xdr } from "@stellar/stellar-sdk";
import type { Attack } from "../../protocol/index";

export const experiments = {
  impostor: "unsigned",
  replay: "unsigned",
  synthetic: "unsigned",
  edited: "unsigned",
  stolen_device: "unsigned",
  helper_leak: "unsigned",
  forged_signature: "altered",
  signature_replay: "duplicate",
  stale_heartbeat: "wait",
  fee_payer: "unsigned",
} as const satisfies Record<Attack["scenario"], string>;

export function labCase(args: string[]): Attack["scenario"] | undefined {
  if (!args.includes("--lab")) return undefined;
  const [flag, name] = args;
  if (flag !== "--lab" || args.length !== 2 || !name || !Object.hasOwn(experiments, name))
    throw Error("Choose exactly one testnet lab scenario");
  return name as Attack["scenario"];
}

/** Preserve nonce, rule and invocation. Submit with only the outer payer's signature. */
export function withoutSigner(entry: xdr.SorobanAuthorizationEntry) {
  const auth = entry.credentials;
  if (auth.type !== "sorobanCredentialsAddressV2") throw Error("Expected V2 authorization");
  const { signature, ...credentials } = auth.addressV2;
  const fields = signature.type === "scvMap" ? signature.map : null;
  const rules = fields?.[0];
  const key = fields?.[1]?.key;
  if (!rules || key?.type !== "scvSymbol" || !key.equals(xdr.ScVal.scvSymbol("signers")))
    throw Error("Expected Noha account credentials");
  return new xdr.SorobanAuthorizationEntry({
    rootInvocation: entry.rootInvocation,
    credentials: xdr.SorobanCredentials.sorobanCredentialsAddressV2(
      new xdr.SorobanAddressCredentials({
        ...credentials,
        signature: xdr.ScVal.scvMap([
          rules,
          new xdr.ScMapEntry({ key, val: xdr.ScVal.scvMap([]) }),
        ]),
      }),
    ),
  });
}
