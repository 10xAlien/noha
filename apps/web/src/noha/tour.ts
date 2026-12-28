/* Judge Mode: eleven steps through the wallet. It opens the screen each step is about and never sends a transaction. */
import type { Screen } from "./poses";

export const TOUR: { title: string; text: string; screen: Screen }[] = [
  {
    title: "Enrollment",
    text: "Select a HEROIC participant. Visit 2 creates an encrypted enrollment and a random ML-DSA signer in this browser.",
    screen: "enroll",
  },
  {
    title: "Return visit",
    text: "Unlock with a later recording of the same participant. Noha checks a second reading before signing.",
    screen: "unlock",
  },
  {
    title: "Create and fund",
    text: "Create one smart account. Friendbot funds its fee payer, which deposits 10 test XLM into the new C address.",
    screen: "create",
  },
  {
    title: "Receive",
    text: "Scan the QR code or copy the address. Testnet transfers from other wallets appear on their own.",
    screen: "receive",
  },
  {
    title: "Send",
    text: "Enter another G or C address and review the amount. A confirmed heartbeat opens a 90-second window for the payment you sign.",
    screen: "send",
  },
  {
    title: "History",
    text: "Follow the receipts to Stellar Expert. Compare the account balance with the native XLM contract.",
    screen: "history",
  },
  {
    title: "Security",
    text: "Export an encrypted backup and keep its recovery code apart. Sign out and unlock again to return to the same account.",
    screen: "security",
  },
  {
    title: "Agent guardrails",
    text: "Try a delegated payment. It needs no heartbeat, only the allowed merchant and today’s limit. Revoking the agent is for good.",
    screen: "agent",
  },
  {
    title: "Attack Lab",
    text: "Run an attack. This browser catches the first six. Each failed transaction shows that Stellar refused the authorization.",
    screen: "lab",
  },
  {
    title: "Transparency",
    text: "Inspect the public features, the verifier and what is replayed. A public recording does not prove physical presence.",
    screen: "transparency",
  },
  {
    title: "Your testnet wallet",
    text: "This guide sent nothing. Go on in the wallet and try each step with your own testnet receipts.",
    screen: "wallet",
  },
];
