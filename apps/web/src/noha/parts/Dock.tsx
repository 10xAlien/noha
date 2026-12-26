/*
 * The one button. It always holds the next step, says what is happening while it happens, and stays in one
 * place on every screen: it travels when the layout changes and never moves otherwise.
 */
import { useEffect, useState } from "react";
import { type Director, ended, type UiState } from "../director";
import { cx, dead, type Links, locked, type Part } from "../view";
import { Arrow, Eeg } from "./icons";

interface Choice {
  label: string;
  act?: () => unknown;
  /** a link instead of a button */
  href?: string;
  /** cream button: hide the arrow. Second button: draw an outline */
  plain?: boolean;
  line?: boolean;
  /** there is no way back from this one */
  final?: boolean;
}

const clear = { amount: "", to: "" };

/** Longer than a double click, and long enough to read a label. */
const READ = 700;

/** False until a new label has stood long enough to be read. */
function useRead(label: string) {
  const [last, see] = useState({ label, read: true });
  // While rendering, so that a second press never meets the new label unprepared.
  if (last.label !== label) see({ label, read: false });
  useEffect(() => {
    if (last.read) return;
    const timer = setTimeout(() => see({ ...last, read: true }), READ);
    return () => clearTimeout(timer);
  }, [last]);
  return last.label === label && last.read;
}

function next(d: Director, s: UiState, links: Links): Choice {
  const { error } = s;
  // Beside the presence and on Receive the failed step has a button of its own.
  if (error?.retry && error.from !== "renew" && s.screen !== "receive")
    return { label: "Try again", act: d.retry, plain: true };
  const wallet = () => d.go("wallet", clear);
  switch (s.screen) {
    case "landing":
      return { label: links.label, href: links.start };
    case "open":
      return dead(s) ? { label: "Open testnet", href: "/?view=wallet" } : { label: "" };
    case "enroll":
      return { label: "Enroll", act: d.enroll };
    case "restore":
      return { label: "Restore wallet", act: d.restore };
    case "unlock":
      return s.asking
        ? { label: "Erase local data", act: d.reset, plain: true, final: true }
        : { label: "Unlock", act: d.unlock };
    case "create":
      return { label: s.data.planned ? "Resume setup" : "Create and fund", act: d.create };
    case "send":
      return { label: "Review payment", act: d.review };
    case "review":
      return { label: "Approve with EEG", act: d.approve, final: true };
    case "sent":
      return { label: "Done", act: wallet, plain: true };
    case "receive":
      return {
        label: COPIED[s.copied] ?? "Copy address",
        act: () => d.copy("address"),
        plain: true,
      };
    case "security":
      if (s.asking) return { label: "Erase local data", act: d.reset, plain: true, final: true };
      return s.backup
        ? {
            label: "I’ve written it down",
            act: () => d.set({ backup: "" }),
            plain: true,
            final: true,
          }
        : { label: "Export backup", act: d.exportBackup, plain: true };
    case "agent": {
      const { agent } = s.data;
      if (!agent || ended(agent)) return { label: "Back to wallet", act: wallet, plain: true };
      return s.asking
        ? { label: "Revoke permanently", act: d.revoke, plain: true, final: true }
        : { label: "Pay as agent", act: d.payAsAgent };
    }
    default:
      return { label: "Send", act: () => d.go("send", clear) };
  }
}

const COPIED: Record<string, string | undefined> = {
  address: "Copied",
  code: "Copied",
  failed: "Select and copy it",
};

function other(d: Director, s: UiState): Choice | null {
  switch (s.screen) {
    case "landing":
      return { label: "See the flow", href: "#flow", line: true };
    case "enroll":
      return { label: "Restore backup", act: () => d.go("restore") };
    case "restore":
      return { label: "Back", act: () => d.go("enroll", { file: null, code: "" }) };
    case "unlock":
      return s.asking
        ? { label: "Keep it", act: d.keep }
        : { label: "Reset demo data", act: d.reset };
    case "create":
      return { label: "Security", act: () => d.visit("security") };
    case "wallet":
      return { label: "Receive", act: () => d.go("receive"), line: true };
    case "send":
      return { label: "Cancel", act: () => d.go("wallet", clear) };
    case "review":
      return { label: "Edit payment", act: () => d.go("send") };
    case "receive": {
      const label =
        s.busy === "fund"
          ? "Funding"
          : s.funded
            ? "10.00 XLM received"
            : s.error?.retry
              ? "Try again"
              : "Fund with Friendbot";
      return { label, act: d.fund, line: true };
    }
    case "security":
      if (s.asking) return { label: "Keep it", act: d.keep };
      return s.backup
        ? { label: COPIED[s.copied] ?? "Copy code", act: () => d.copy("code") }
        : { label: "Reset demo data", act: d.reset };
    case "agent": {
      const { agent } = s.data;
      if (!agent || ended(agent)) return null;
      return s.asking
        ? { label: "Keep agent", act: d.keep }
        : { label: "Revoke agent", act: d.revoke };
    }
    default:
      return null;
  }
}

export function Dock({ d, s, links }: Part & { links: Links }) {
  const busy = locked(s);
  const a = next(d, s, links);
  const b = other(d, s);
  // The same press, twice, must not answer a question or approve a payment that nobody has read.
  const held = !useRead(a.label) && !!a.final;
  const cls = cx("cta", busy ? "read" : s.screen === "send" && !!d.problem() && "wait");
  const face = (
    <span className="cta-in">
      <span>{busy ? s.label || "Opening" : a.label}</span>
      {busy ? <Eeg /> : !a.plain && <Arrow />}
    </span>
  );
  const ref = (el: HTMLElement | null) => {
    d.button = el;
  };
  return (
    <div className="dock">
      {a.href ? (
        <a className={cls} href={a.href} ref={ref} aria-disabled={busy || undefined}>
          {face}
        </a>
      ) : (
        <button
          type="button"
          className={cls}
          // not `disabled`: that would drop keyboard focus, and this button keeps it from Enroll to Done
          aria-disabled={busy || held}
          aria-live="polite"
          ref={ref}
          onKeyDown={(e) => {
            // Holding Enter would press it again and again.
            if (e.key === "Enter" && e.repeat) e.preventDefault();
          }}
          onClick={() => {
            if (!busy && !held) void a.act?.();
          }}
        >
          {face}
        </button>
      )}
      {b?.href ? (
        <a className="alt line" href={b.href}>
          {b.label}
        </a>
      ) : (
        b && (
          <button
            type="button"
            className={cx("alt", b.line && "line")}
            disabled={busy}
            aria-disabled={held}
            onClick={() => {
              if (!held) void b.act?.();
            }}
          >
            {b.label}
          </button>
        )
      )}
    </div>
  );
}
