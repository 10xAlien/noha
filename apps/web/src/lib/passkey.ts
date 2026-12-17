import type { VaultSnapshot } from "@noha/protocol";
import { stroops } from "./amount";
import type { Payment } from "./app";
import { localOrigin as origin } from "./loopback";

export type PublicKeyCredentialJSON = ReturnType<PublicKeyCredential["toJSON"]>;
export const PASSKEY_LIMIT = stroops("100");

export const localhostSecurity = `${origin}/?view=security`;

export function passkeyRequired(vault: VaultSnapshot | undefined, amount: bigint) {
  return vault?.passkey === true && amount > everydayRemaining(vault);
}

export function everydayRemaining(vault: VaultSnapshot) {
  return PASSKEY_LIMIT - (vault.guarded ? stroops(vault.account?.spentToday ?? "0") : 0n);
}

export function passkeyOrigin() {
  return typeof window !== "undefined" && location.origin === origin && window.isSecureContext;
}

// The fragment never reaches either server. Send consumes only the two editable fields.
export function localhostSend({ amount, recipient }: Pick<Payment, "amount" | "recipient">) {
  const draft = new URLSearchParams({ amount, recipient });
  return `${origin}/?view=send#${draft}`;
}

export function passkeySupport(): string | null {
  if (!passkeyOrigin()) return "Open Noha on localhost to use a passkey.";
  if (
    !navigator.credentials ||
    typeof PublicKeyCredential === "undefined" ||
    typeof PublicKeyCredential.parseCreationOptionsFromJSON !== "function" ||
    typeof PublicKeyCredential.parseRequestOptionsFromJSON !== "function" ||
    typeof PublicKeyCredential.prototype.toJSON !== "function"
  )
    return "Use a browser that supports WebAuthn JSON and passkeys.";
  return null;
}

async function promptUser(
  operation: () => Promise<Credential | null>,
): Promise<PublicKeyCredentialJSON> {
  const error = passkeySupport();
  if (error) throw Error(error);
  try {
    const credential = await operation();
    if (credential instanceof PublicKeyCredential) return credential.toJSON();
  } catch (cause) {
    if (cause instanceof DOMException) {
      if (cause.name === "InvalidStateError")
        throw Error("This passkey is already registered. Check Security.");
      if (cause.name === "NotAllowedError" || cause.name === "AbortError")
        throw Error("Passkey confirmation was cancelled or timed out. Try again.");
    }
  }
  throw Error("The browser could not confirm the passkey. Check your authenticator and retry.");
}

export function createPasskey(options: PublicKeyCredentialCreationOptionsJSON) {
  if (
    options.rp.id !== "localhost" ||
    options.authenticatorSelection?.userVerification !== "required"
  )
    throw Error("Invalid passkey setup request.");
  return promptUser(() =>
    navigator.credentials.create({
      publicKey: PublicKeyCredential.parseCreationOptionsFromJSON(options),
    }),
  );
}

export function getAssertion(options: PublicKeyCredentialRequestOptionsJSON) {
  if (
    options.rpId !== "localhost" ||
    options.userVerification !== "required" ||
    !options.allowCredentials?.length
  )
    throw Error("Invalid passkey approval request.");
  return promptUser(() =>
    navigator.credentials.get({
      publicKey: PublicKeyCredential.parseRequestOptionsFromJSON(options),
    }),
  );
}
