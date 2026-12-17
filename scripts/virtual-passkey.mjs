// Offline WebAuthn interoperability test. Run only in a new isolated browser.
// Chromium creates each disposable ES256 key internally. No account or device enrollment.
import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const challenges = JSON.parse(readFileSync(0, "utf8"));
if (
  !Array.isArray(challenges) ||
  challenges.length < 1 ||
  challenges.length > 16 ||
  challenges.some((value) => typeof value !== "string" || !/^[0-9a-f]{64}$/.test(value)) ||
  new Set(challenges).size !== challenges.length
) {
  throw new Error("Expected one unique local challenge per disposable account");
}
const origin = "http://localhost:3000";
const browser = await chromium.launch({
  channel: process.env.NOHA_BROWSER === "chrome" ? "chrome" : undefined,
  headless: true,
});
try {
  const proofs = [];
  for (const challenge of challenges) {
    const context = await browser.newContext({ serviceWorkers: "block" });
    await context.route("**/*", (route) => {
      if (route.request().url() !== `${origin}/`) return route.abort();
      return route.fulfill({
        status: 200,
        contentType: "text/html",
        body: "<!doctype html><title>Local WebAuthn test</title>",
      });
    });
    const page = await context.newPage();
    const cdp = await context.newCDPSession(page);
    await cdp.send("WebAuthn.enable");
    const { authenticatorId } = await cdp.send("WebAuthn.addVirtualAuthenticator", {
      options: {
        protocol: "ctap2",
        transport: "internal",
        hasResidentKey: true,
        hasUserVerification: true,
        isUserVerified: true,
        automaticPresenceSimulation: true,
      },
    });
    await page.goto(origin);
    const response = await page.evaluate(
      async ({ seed, digest }) => {
        const registration = await navigator.credentials.create({
          publicKey: {
            challenge: new Uint8Array(seed),
            rp: { id: "localhost", name: "Noha local test" },
            user: {
              id: crypto.getRandomValues(new Uint8Array(32)),
              name: "local-test",
              displayName: "Ephemeral test",
            },
            pubKeyCredParams: [{ type: "public-key", alg: -7 }],
            authenticatorSelection: { userVerification: "required", residentKey: "required" },
            timeout: 12000,
            attestation: "none",
          },
        });
        const assertion = await navigator.credentials.get({
          publicKey: {
            challenge: new Uint8Array(digest),
            rpId: "localhost",
            userVerification: "required",
            allowCredentials: [{ type: "public-key", id: registration.rawId }],
            timeout: 12000,
          },
        });
        if (
          registration.id !== assertion.id ||
          registration.response.getPublicKeyAlgorithm() !== -7
        )
          throw new Error("Unexpected virtual authenticator");
        const encode = (raw) => btoa(String.fromCharCode(...new Uint8Array(raw)));
        return {
          publicKey: encode(registration.response.getPublicKey()),
          signature: encode(assertion.response.signature),
          authenticatorData: encode(assertion.response.authenticatorData),
          clientData: encode(assertion.response.clientDataJSON),
        };
      },
      { seed: Array.from(randomBytes(32)), digest: Array.from(Buffer.from(challenge, "hex")) },
    );
    proofs.push(response);
    await cdp.send("WebAuthn.removeVirtualAuthenticator", { authenticatorId });
    await context.close();
  }
  process.stdout.write(JSON.stringify(proofs));
} finally {
  await browser.close();
}
