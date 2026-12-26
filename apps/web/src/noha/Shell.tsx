"use client";
/*
 * Mounts the shell above the routes and keeps it there. The landing page and the wallet are two addresses of
 * one interface, so this is the only file that turns screens into addresses and back.
 */
import { usePathname, useRouter } from "next/navigation";
import { type MouseEvent as Press, useEffect, useRef, useState, useTransition } from "react";
import { consoleLink, hosted, startLabel } from "@/app/site/links";
import { Director } from "./director";
import { Noha } from "./Noha";
import type { Screen } from "./poses";
import { wallet } from "./source";
import type { Links } from "./view";
import { closed, type NohaWallet } from "./wallet";

/** Links into the wallet have always named a view. Some screens share one. */
const VIEWS: Record<Exclude<Screen, "landing" | "open">, string> = {
  enroll: "onboarding",
  restore: "onboarding",
  unlock: "onboarding",
  create: "onboarding",
  wallet: "wallet",
  receive: "receive",
  send: "send",
  review: "send",
  sent: "send",
  history: "history",
  security: "security",
  agent: "agents",
  lab: "attacks",
  transparency: "transparency",
};
/** Every other view, such as onboarding, means wherever the person belongs. */
const SCREENS: Record<string, Screen | undefined> = {
  wallet: "wallet",
  console: "wallet",
  receive: "receive",
  send: "send",
  history: "history",
  security: "security",
  agents: "agent",
  attacks: "lab",
  transparency: "transparency",
};

const trim = (path: string) => path.replace(/\/$/, "");
const view = (search: string) => new URLSearchParams(search).get("view");
const asked = () => (trim(location.pathname) ? "landing" : SCREENS[view(location.search) ?? ""]);

const links: Links = {
  home: "/site",
  how: "/site/how-it-works",
  security: "/site/security",
  flow: "#flow",
  start: consoleLink("onboarding"),
  label: startLabel,
  short: hosted ? "Demo" : "Start",
  lede: hosted
    ? "Replay public recordings and simulated payments in your browser."
    : "Try it with public EEG recordings, no headset needed.",
};

/** In a build without a wallet the shell only draws the landing page, where every button is a link. */
const showcase = {
  participants: [5],
  enrollVisit: 2,
  replay: "",
  visits: () => [4],
  getState: () => closed,
  subscribe: () => () => {},
} as Partial<NohaWallet> as NohaWallet;

const plain = (e: MouseEvent | Press) =>
  !e.defaultPrevented && !e.button && !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey);

function Live({ landing }: { landing: boolean }) {
  const router = useRouter();
  const [d] = useState(
    () => new Director({ wallet: wallet ?? showcase, screen: landing ? "landing" : "open" }),
  );
  const [loading, load] = useTransition();
  /** The address that the router is still loading. The browser does not show it yet. */
  const bound = useRef<URL | null>(null);
  useEffect(() => {
    if (!loading) bound.current = null;
  }, [loading]);

  useEffect(() => {
    if (!wallet) return;
    d.onScreen = (screen, replace) => {
      if (screen === "open") return;
      const path = screen === "landing" ? links.home : `/?view=${VIEWS[screen]}`;
      const to = new URL(path, location.origin);
      const at = bound.current ?? location;
      const here = trim(at.pathname) === trim(to.pathname);
      if (here && view(at.search) === view(to.search)) return;
      if (here && !bound.current) {
        if (replace) history.replaceState(null, "", to);
        else history.pushState(null, "", to);
        return;
      }
      // Also when this only turns back: the router then drops the page that was still loading.
      bound.current = to;
      load(() => router[replace ? "replace" : "push"](path, { scroll: false }));
    };
    const back = () => {
      bound.current = null;
      d.followRoute(asked());
    };
    /** The link on the landing page that leads into the wallet, or null for every other one. */
    const target = (e: Event) => {
      const link = (e.target as Element | null)?.closest?.("a");
      if (d.state.screen !== "landing" || !link || link.target) return null;
      const inside = link.origin === location.origin && link.pathname === "/" && view(link.search);
      return inside ? link : null;
    };
    const enter = (e: MouseEvent) => {
      const link = target(e);
      if (!link || !plain(e)) return;
      e.preventDefault();
      // The hero has to be on screen for the move that starts there.
      const top = scrollY;
      scrollTo({ top: 0, behavior: "instant" });
      const screen = SCREENS[view(link.search) ?? ""];
      if (screen === "transparency") d.openPaper(link, () => scrollTo({ top }));
      else void d.start(screen);
    };
    /** Reading the vault takes a moment, so it starts when someone reaches for a link into the wallet. */
    const reach = (e: Event) => {
      if (target(e)) void d.wallet.open();
    };
    const lock = () => d.wallet.lock();
    addEventListener("popstate", back);
    // Leaving the page closes the vault, as signing out does.
    addEventListener("pagehide", lock);
    document.addEventListener("click", enter);
    document.addEventListener("pointerover", reach, { passive: true });
    document.addEventListener("focusin", reach);
    return () => {
      removeEventListener("popstate", back);
      removeEventListener("pagehide", lock);
      document.removeEventListener("click", enter);
      document.removeEventListener("pointerover", reach);
      document.removeEventListener("focusin", reach);
    };
  }, [d, router]);

  // biome-ignore lint/correctness/useExhaustiveDependencies: only the address this page was opened with counts
  useEffect(() => {
    if (!wallet) return;
    if (landing) return router.prefetch(links.start);
    router.prefetch(links.home);
    const network = new URLSearchParams(location.search).get("network");
    if (network && network !== "testnet")
      d.stop("Only Stellar testnet is supported. Remove the network override to continue.");
    else d.boot(asked());
  }, []);

  return (
    <Noha
      director={d}
      links={links}
      onHome={(e) => {
        if (!wallet || !plain(e) || d.state.screen === "landing" || d.state.stopped) return;
        e.preventDefault();
        d.leave();
      }}
    />
  );
}

export function Shell() {
  const path = trim(usePathname());
  const landing = path === "/site" || (hosted && !path);
  return landing || (wallet && !path) ? <Live landing={landing} /> : null;
}
