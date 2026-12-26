import type { NohaWallet } from "./wallet";

/** The wallet behind the shell. scripts/site.mjs puts the browser wallet here when it builds that wallet. */
export const wallet: NohaWallet | null = null;
