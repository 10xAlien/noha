"use client";

import type { Attack } from "@noha/protocol";
import { useState } from "react";
import { vaultApi } from "./vault";

// Keep the request and public receipts alive when the wallet changes screens.
export function useTestnetChecks() {
  const [attempts, record] = useState<Attack[]>([]);
  const [pending, waitFor] = useState<Attack["scenario"]>();
  async function run(scenario: Attack["scenario"]) {
    if (pending) return;
    waitFor(scenario);
    try {
      const result = await vaultApi.attack(scenario);
      record((rows) => [result, ...rows]);
    } catch {
      record((rows) => [
        {
          scenario,
          runId: crypto.randomUUID(),
          step: "finish",
          status: "error",
          detail:
            "Lost the engine response. Check deployments/transactions.local.md before trying again.",
        },
        ...rows,
      ]);
    } finally {
      waitFor(undefined);
    }
  }
  return { attempts, pending, run };
}
