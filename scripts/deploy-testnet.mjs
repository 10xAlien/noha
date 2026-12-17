// Deploy the checksummed release. The demo keeps repaired addresses out of the checkout.
try {
  const { deployTestnet } = await import("../packages/sdk/src/deploy.mjs");
  await deployTestnet(process.argv.includes("--demo"));
} catch (error) {
  // Never print exception bodies, signing material or remote responses.
  console.error(
    error.name === "DeploymentError"
      ? error.message
      : error.code === "ERR_MODULE_NOT_FOUND"
        ? "Install the locked SDK dependencies with corepack pnpm install --frozen-lockfile."
        : "Testnet setup failed. Run make doctor and check contracts/release/SHA256SUMS.",
  );
  process.exitCode = 1;
}
