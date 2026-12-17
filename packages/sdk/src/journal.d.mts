import type { rpc } from "@stellar/stellar-sdk";

export function testnetJournal(
  mode: "deploy" | "lab" | "synthetic" | "replay" | "console" | "guarded",
  payer: string,
  file?: string,
  observe?: (row: {
    action: string;
    hash: string | null;
    status: string;
    ledger: string;
    fee: string;
  }) => void,
): {
  prepared(action: string, hash: string): void;
  submitted(action: string, hash: string, sent: { hash: string; status: string }): void;
  confirmed(action: string, hash: string, result: rpc.Api.GetTransactionResponse): void;
  friendbot(
    request: () => Promise<Response>,
    lookup: (hash: string) => Promise<rpc.Api.GetTransactionResponse>,
  ): Promise<Response>;
};
