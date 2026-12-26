import type { Scenario } from "./wallet";

export type Runs = "Local + testnet" | "Testnet" | "Simulated";

/** In the order of the landing page, which describes the same ten. */
export const ATTACKS: { id: Scenario; name: string; what: string; stops: string; runs: Runs }[] = [
  {
    id: "impostor",
    name: "Impostor",
    what: "Another participant’s recording tries to open the vault.",
    stops: "Identity",
    runs: "Local + testnet",
  },
  {
    id: "replay",
    name: "Replayed EEG",
    what: "The enrollment recording comes back as a new reading.",
    stops: "Identity",
    runs: "Local + testnet",
  },
  {
    id: "synthetic",
    name: "Synthetic EEG",
    what: "A zero feature vector stands in for a brain signal.",
    stops: "Sensor",
    runs: "Local + testnet",
  },
  {
    id: "edited",
    name: "Edited signal",
    what: "Reordered features pose as a fresh reading.",
    stops: "Sensor",
    runs: "Local + testnet",
  },
  {
    id: "stolen_device",
    name: "Locked device",
    what: "A payment arrives after the vault locks.",
    stops: "Key",
    runs: "Local + testnet",
  },
  {
    id: "helper_leak",
    name: "Helper integrity",
    what: "Someone changes the encrypted record on the device.",
    stops: "Key",
    runs: "Local + testnet",
  },
  {
    id: "forged_signature",
    name: "Forged signature",
    what: "An altered ML-DSA signature reaches Stellar.",
    stops: "Account",
    runs: "Testnet",
  },
  {
    id: "signature_replay",
    name: "Signature replay",
    what: "A second invocation reuses a consumed authorization.",
    stops: "Account",
    runs: "Testnet",
  },
  {
    id: "stale_heartbeat",
    name: "Stale heartbeat",
    what: "A signed transfer arrives after the 90-second window. Allow two minutes.",
    stops: "Account",
    runs: "Testnet",
  },
  {
    id: "fee_payer",
    name: "Quantum break",
    what: "An attacker controls the fee payer.",
    stops: "Account",
    runs: "Simulated",
  },
];
