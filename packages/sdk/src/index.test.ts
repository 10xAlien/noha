import { readFileSync } from "node:fs";
import {
  Address,
  buildAuthorizationEntryPreimage,
  hash,
  Networks,
  xdr,
} from "@stellar/stellar-sdk";
import { expect, test } from "vitest";
import { authDigest, authorizeTestnet, authPayload, signatureData } from "./index";
import { labCase, withoutSigner } from "./lab";

const account = "CAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABSC4";
const payload = Uint8Array.from({ length: 32 }, (_, i) => i);
const raw = readFileSync(new URL("../../../services/neuro/tests/mldsa44.bin", import.meta.url));
const fixture = { publicKey: raw.subarray(32, 1344), signature: raw.subarray(1344) };

test("matches AuthDigestPreimage::digest in the Rust verifier tests", () => {
  const digest = authDigest(account, payload, [1, 3]);
  expect(Buffer.from(digest).toString("hex")).toBe(
    "e1c1063e66da84ed66e4a5da3addd20845322c6bc662e4540691fd9f799a18d3",
  );
  expect(authDigest(account, payload, [3, 1])).not.toEqual(digest);
  expect(() => authDigest(account, payload, [2 ** 32])).toThrow();
  expect(() => authDigest(account, payload.slice(1), [1])).toThrow();
});

test("encodes the same public fixture and length as the Soroban verifier", () => {
  expect(signatureData(fixture)).toHaveLength(3800);
  expect(() => signatureData({ ...fixture, signature: raw.slice(-10) })).toThrow();
  const result = authPayload(account, fixture, [1]);
  expect(result.map?.length).toBe(2);
  expect(result.toXdr("hex")).toContain(Buffer.from(hash(fixture.publicKey)).toString("hex"));
});

test("binds expiration, nonce and account before invoking the signer", async () => {
  const address = Address.fromString(account).toScAddress();
  const entry = new xdr.SorobanAuthorizationEntry({
    credentials: xdr.SorobanCredentials.sorobanCredentialsAddressV2(
      new xdr.SorobanAddressCredentials({
        address,
        nonce: 19n,
        signatureExpirationLedger: 0,
        signature: xdr.ScVal.scvVoid(),
      }),
    ),
    rootInvocation: new xdr.SorobanAuthorizedInvocation({
      function: xdr.SorobanAuthorizedFunction.sorobanAuthorizedFunctionTypeContractFn(
        new xdr.InvokeContractArgs({
          contractAddress: address,
          functionName: "heartbeat",
          args: [xdr.ScVal.scvAddress(address), xdr.ScVal.scvU32(1)],
        }),
      ),
      subInvocations: [],
    }),
  });
  const host = hash(buildAuthorizationEntryPreimage(entry, 100, Networks.TESTNET).toXdr());
  // Reuse public bytes for serialization only. Rust tests verify the original signed message.
  const signer = {
    verifier: account,
    commitment: hash(fixture.publicKey),
    sign: async (digest: Uint8Array, context: string) => {
      expect(digest).toEqual(authDigest(account, host, [0]));
      expect(context).toBe("noha:auth:v1");
      return fixture;
    },
  };
  const result = await authorizeTestnet(entry, account, 0, 100, signer);
  if (result.credentials.type !== "sorobanCredentialsAddressV2")
    throw Error("V2 credentials required");
  expect(labCase(["--lab", "impostor"])).toBe("impostor");
  expect(() => labCase(["--lab", "unknown"])).toThrow();
  const unsigned = withoutSigner(result);
  expect(unsigned.toXdr().length).toBeLessThan(result.toXdr().length);
  expect(unsigned.rootInvocation.toXdr()).toEqual(result.rootInvocation.toXdr());
  expect(result.credentials.addressV2.signatureExpirationLedger).toBe(100);
  expect(result.credentials.addressV2.signature.toXdr()).toEqual(
    authPayload(account, fixture, [0]).toXdr(),
  );
  await expect(
    authorizeTestnet(entry, account, 0, 100, { ...signer, commitment: payload }),
  ).rejects.toThrow("Unexpected neural key");
});
