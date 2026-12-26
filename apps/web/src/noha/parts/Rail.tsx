/* The logo pill. On the landing page and at sign-in it is 240 × 48; in the dashboard the same element is the sidebar. */
import type { MouseEvent } from "react";
import { presence } from "../director";
import { isApp, isDocked, isMoney, sizeOf } from "../poses";
import { cx, group, type Links, type Part } from "../view";
import { Mark, type Place, PlaceIcon } from "./icons";
import { Ledger } from "./Ledger";

const NAMES: Record<Place, string> = {
  wallet: "Wallet",
  receive: "Receive",
  send: "Send",
  history: "History",
  security: "Security",
  agent: "Agent guardrails",
  lab: "Attack Lab",
  transparency: "Transparency",
};

function PlaceButton({ d, s, to, name = NAMES[to] }: Part & { to: Place; name?: string }) {
  const here = s.screen === to || (to === "send" && (s.screen === "review" || s.screen === "sent"));
  return (
    <button
      type="button"
      className="place"
      title={NAMES[to]}
      aria-label={NAMES[to]}
      aria-current={here ? "page" : undefined}
      aria-disabled={!!s.busy}
      onClick={(e) => {
        if (to === "transparency") d.origin(e.currentTarget);
        d.visit(to);
      }}
    >
      <PlaceIcon of={to} />
      <span>{name}</span>
    </button>
  );
}

/** What the sidebar says under the participant's name. */
function status({ s }: Part) {
  if (isMoney(s.screen) && !isDocked(s.screen)) return `Visit ${s.data.visit}`;
  return s.beating ? `Heartbeat, ${s.left} s` : presence(s);
}

export function Rail({
  d,
  s,
  links,
  onHome,
}: Part & { links: Links; onHome?: (e: MouseEvent) => void }) {
  const rail = group(s, isApp);
  const who = s.data.enrolled ?? s.person;
  const wide = sizeOf(d.w) === "wide";
  return (
    <aside
      className="rail"
      ref={(el) => {
        d.rail = el;
      }}
    >
      <div className="rail-top">
        <a className="logo" href={links.home} aria-label="Noha home" onClick={onHome}>
          <Mark />
          <span>noha</span>
        </a>
        <button
          type="button"
          className="net mono"
          title="What’s real, what’s replayed"
          onClick={(e) => d.openPaper(e.currentTarget)}
        >
          <i />
          Testnet
        </button>
      </div>
      {rail.on && (
        <>
          <nav className={cx("places", rail.cls)} aria-label="Account">
            <PlaceButton d={d} s={s} to="wallet" />
            <PlaceButton d={d} s={s} to="receive" />
            <PlaceButton d={d} s={s} to="send" />
            <PlaceButton d={d} s={s} to="history" />
            <hr />
            <PlaceButton d={d} s={s} to="security" />
            <PlaceButton d={d} s={s} to="agent" />
            <PlaceButton d={d} s={s} to="lab" />
            <hr />
            <PlaceButton d={d} s={s} to="transparency" />
          </nav>
          <div className={cx("me", rail.cls)}>
            <button
              type="button"
              className="who"
              aria-expanded={wide ? undefined : s.menu === "person"}
              onClick={() => (wide ? d.visit("wallet") : d.toggle("person"))}
            >
              <span
                className="slot"
                aria-hidden="true"
                ref={(el) => {
                  d.slot = el;
                }}
              >
                {who}
              </span>
              <span>
                <b>Participant {who}</b> <small>{status({ d, s })}</small>
              </span>
            </button>
            <div className="me-acts">
              <button type="button" onClick={d.judge}>
                Judge Mode
              </button>
              <button type="button" aria-disabled={!!s.busy} onClick={d.signOut}>
                Sign out
              </button>
            </div>
          </div>
        </>
      )}
    </aside>
  );
}

/** Phones: the sidebar's places as a tab bar. */
export function Tabs({ d, s }: Part) {
  const rail = group(s, isApp);
  if (!rail.on) return null;
  return (
    <nav className={cx("tabs", rail.cls)} aria-label="Account">
      <PlaceButton d={d} s={s} to="wallet" />
      <PlaceButton d={d} s={s} to="history" />
      <PlaceButton d={d} s={s} to="security" />
      <PlaceButton d={d} s={s} to="agent" name="Agent" />
      <PlaceButton d={d} s={s} to="lab" />
    </nav>
  );
}

/** Participant menu, where there is no room for it in the sidebar. */
export function Menu({ d, s }: Part) {
  if (!s.menu) return null;
  return (
    <>
      <button
        type="button"
        className="scrim"
        aria-label={s.menu === "facts" ? "Close details" : "Close menu"}
        onClick={() => d.toggle(s.menu)}
      />
      {s.menu === "person" && (
        <div className="menu">
          <p>
            Participant {s.data.enrolled ?? s.person}
            <span>Visit {s.data.visit}</span>
          </p>
          <Ledger d={d} s={s} />
          <button type="button" onClick={d.judge}>
            Judge Mode
          </button>
          <button type="button" aria-disabled={!!s.busy} onClick={d.signOut}>
            Sign out
          </button>
        </div>
      )}
    </>
  );
}
