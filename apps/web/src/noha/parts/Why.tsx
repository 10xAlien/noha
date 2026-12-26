import { short, txLink } from "../format";
import type { Problem } from "../wallet";

/**
 * Why a step failed. It stands where the hint was, and the exact code is there for anyone checking. The ID of
 * a transaction that testnet has not confirmed yet is a link.
 */
export function Why({ error: { message, code = "" } }: { error: Problem }) {
  const [id] = /[0-9a-f]{64}/.exec(code) ?? [];
  return (
    <span role="alert">
      {message}
      {"\u2002"}
      {code && (
        <small className="mono" data-testid="error-code" title={code}>
          {id ? code.replace(id, "") : code}
          {id && (
            <a href={txLink(id)} target="_blank" rel="noreferrer">
              {short(id)}
            </a>
          )}
        </small>
      )}
    </span>
  );
}
