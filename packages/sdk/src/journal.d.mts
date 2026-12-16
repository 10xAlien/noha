import type { rpc } from "@stellar/stellar-sdk";

export function testnetJournal(
  mode: "deploy" | "synthetic" | "replay",
  payer: string,
  file?: string,
): {
  prepared(action: string, hash: string): void;
  submitted(action: string, hash: string, sent: { hash: string; status: string }): void;
  confirmed(action: string, hash: string, result: rpc.Api.GetTransactionResponse): void;
  friendbot(
    request: () => Promise<Response>,
    lookup: (hash: string) => Promise<rpc.Api.GetTransactionResponse>,
  ): Promise<Response>;
};
