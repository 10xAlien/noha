import { txLink } from "../format";
import type { Receipt } from "../wallet";

/** The confirmed transaction behind the sentence it ends. */
export const Proof = ({ of }: { of: Receipt }) => (
  <a href={txLink(of.hash)} target="_blank" rel="noreferrer">
    Receipt
  </a>
);
