"use client";
import type { Account, AgentRequest, Attack, EngineEvent, VaultSnapshot } from "@noha/protocol";
import { createContext, useContext } from "react";
import type { Snapshot } from "./engine";
export const nav = {
  console: [
    "Neural Console",
    "widget-5",
    "Your brain signal, identity match and on-chain presence.",
  ],
  wallet: ["Wallet", "wallet", "Balances, activity and spending limits."],
  attacks: ["Attack Lab", "test-tube", "Explore each test and its outcome."],
  security: ["Security", "shield-check", "Signers, rules and recovery for your account."],
  agents: [
    "Agent guardrails",
    "cpu",
    "Your agent spends within these rules. Above them, it asks you.",
  ],
  transparency: [
    "Transparency",
    "chart-2",
    "Public measurements, test results and open questions.",
  ],
  send: ["Send", "plain-3", "From your smart account"],
  testnet: [
    "Stellar testnet",
    "global",
    "Fund a smart account and approve up to 1 test XLM with return EEG.",
  ],
  history: ["Activity", "history", "Every payment in this session."],
  authentication: ["Authentication", "fingerprint", "Enroll, unlock and sign with EEG."],
  onboarding: ["Get started", "user-check-rounded", ""],
  restore: ["Restore", "restart", ""],
} as const;
export type View = keyof typeof nav;
export type Payment = { recipient: string; amount: string; agent?: AgentRequest };
export type App = Snapshot & {
  mode?: EngineEvent["mode"];
  lab: {
    pending?: Attack["scenario"];
    attempts: Attack[];
    run: (scenario: Attack["scenario"]) => Promise<void>;
  };
  vault?: VaultSnapshot;
  setVault: (data: VaultSnapshot) => void;
  account?: Account;
  request?: AgentRequest;
  present: boolean;
  go: (view: View) => void;
  toast: (msg: string) => void;
  refresh: () => void;
  unlock: () => void;
  approve: (payment: Payment) => void;
  tour: number;
  startTour: () => void;
  pausedStep: number;
  pauseTour: (step: number) => void;
};
export const AppContext = createContext<App | null>(null);
export function useApp() {
  const app = useContext(AppContext);
  if (!app) throw Error("App context missing");
  return app;
}
export const channels = ["AF7", "AF8", "TP9", "TP10"] as const;
export function shorten(text: string) {
  return text.length > 18 ? `${text.slice(0, 6)}…${text.slice(-5)}` : text;
}
