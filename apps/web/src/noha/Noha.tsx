"use client";
/*
 * The shell. One root, one canvas, one sidebar, one number, one button, for the whole journey.
 *
 * Shell.tsx mounts it once, above the routes, and no route change unmounts it: everything that morphs is an
 * element or a canvas that is still there afterwards. The order of the children is also the stacking order.
 */
import { type MouseEvent, useEffect, useLayoutEffect, useSyncExternalStore } from "react";
import type { Director } from "./director";
import { RecentActivity } from "./parts/Activity";
import { Dock } from "./parts/Dock";
import { Figure } from "./parts/Figure";
import { Nav, TopBar, Tour } from "./parts/Header";
import { Menu, Rail, Tabs } from "./parts/Rail";
import { isApp, isDocked } from "./poses";
import { AgentFacts } from "./screens/Agent";
import { AttackLab } from "./screens/AttackLab";
import { History } from "./screens/History";
import { Hero, HeroLead } from "./screens/Landing";
import { Presence, Under } from "./screens/Money";
import { Address, QrTile, ReceiveHelp } from "./screens/Receive";
import { SecurityFacts, SecurityWords } from "./screens/Security";
import { SignIn } from "./screens/SignIn";
import { Transparency } from "./screens/Transparency";
import { cx, type Links, type Part } from "./view";
import "./noha.css";

const useCommit = typeof window === "undefined" ? useEffect : useLayoutEffect;

export function Noha({
  director: d,
  links,
  onHome,
}: {
  director: Director;
  links: Links;
  /** the logo was pressed */
  onHome?: (e: MouseEvent) => void;
}) {
  const s = useSyncExternalStore(d.subscribe, d.getState, d.getState);
  useCommit(() => d.mount(), [d]);
  useCommit(() => d.committed());

  const part: Part = { d, s };
  const { screen, prev } = s;
  const landing = screen === "landing";
  return (
    // biome-ignore lint/a11y/noStaticElementInteractions: the pointer only tilts the drawing, and Escape closes what is open
    <div
      ref={(el) => {
        d.root = el;
      }}
      id={landing ? undefined : "main"}
      {...(landing ? { role: "region", "aria-label": "Introduction" } : { role: "main" })}
      className={cx(
        "noha",
        isApp(screen) ? "app" : "flow",
        !!prev && "moving",
        isApp(prev) && !isApp(screen) && "leave",
        `at-${screen}`,
        isDocked(screen) && "docked lists",
        (s.over === "open" || screen === "transparency") && "over",
        s.tour >= 0 && "touring",
        s.menu === "facts" && "facts",
      )}
      onKeyDown={(e) => {
        if (e.key === "Escape") d.escape();
      }}
      onPointerMove={(e) => {
        const { signal } = d;
        if (!signal?.running) return;
        const b = e.currentTarget.getBoundingClientRect();
        signal.px = ((e.clientX - b.left) / b.width) * 2 - 1;
        signal.py = ((e.clientY - b.top) / b.height) * 2 - 1;
      }}
      onPointerLeave={() => {
        if (d.signal) d.signal.px = d.signal.py = 0;
      }}
    >
      <Hero {...part} />
      <Rail {...part} links={links} onHome={onHome} />
      <Nav {...part} links={links} />
      <TopBar {...part} />
      <div className="stay">
        {/* biome-ignore lint/a11y/noAriaHiddenOnFocusable: a drawing. The words and buttons say what it shows */}
        <canvas
          className="sig"
          aria-hidden="true"
          ref={(el) => {
            d.canvas = el;
          }}
        />
      </div>
      <div className="col">
        <HeroLead {...part} links={links} />
        <SignIn {...part} />
      </div>
      <div className="col a">
        <Address {...part} />
        <SecurityWords {...part} />
      </div>
      <Figure {...part} />
      <Under {...part} />
      <Presence {...part} />
      <QrTile {...part} />
      <RecentActivity {...part} />
      <ReceiveHelp {...part} />
      <AgentFacts {...part} />
      <SecurityFacts {...part} />
      <History {...part} />
      <AttackLab {...part} />
      <Dock {...part} links={links} />
      <Tabs {...part} />
      <Menu {...part} />
      <Transparency {...part} />
      <Tour {...part} />
    </div>
  );
}
