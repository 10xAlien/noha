import type { Part } from "../view";

/** Short phones have no room for the facts under the button. There, and only there, this brings them up as a sheet. */
export const Details = ({ d, s }: Part) => (
  <button
    type="button"
    className="more"
    aria-expanded={s.menu === "facts"}
    onClick={() => d.toggle("facts")}
  >
    Details
  </button>
);
