export default {
  devIndicators: false,
  // Preserve assets used by other running local vaults during isolated browser tests.
  distDir: process.env.NOHA_ISOLATED_BUILD === "1" ? ".cache/preview-next" : ".next",
};
