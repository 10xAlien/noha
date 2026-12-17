import type { Keypair, rpc } from "@stellar/stellar-sdk";

export function loadPayer(
  server: rpc.Server,
  role?: "deploy" | "wallet" | "lab",
  directory?: URL,
): Promise<Keypair>;

export function readTestnet<T>(read: () => Promise<T>): Promise<T>;
