"use client";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { heroPlacement, type Word } from "./placement";

// The landing's particle field. Its poster (the children) is the first paint and stays for
// reduced motion, software-only WebGL and failed loads; three.js loads once the page is idle.
export function Field({ children }: { children: ReactNode }) {
  const host = useRef<HTMLDivElement>(null);
  const [live, setLive] = useState(false);
  useEffect(() => {
    const element = host.current;
    if (!element) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const word = document.querySelector<HTMLElement>("[data-signal]");
    // The display word's box at scroll 0, from layout offsets, which its intro does not move.
    const anchor = (): Word => {
      if (!word) return null;
      let top = 0;
      for (let node: HTMLElement | null = word; node; node = node.offsetParent as HTMLElement) {
        top += node.offsetTop;
      }
      return { top, size: Number.parseFloat(getComputedStyle(word).fontSize) || 0 };
    };
    // Seat the poster where the field will draw its first frame.
    let seating = 0;
    const seat = () => {
      cancelAnimationFrame(seating);
      seating = requestAnimationFrame(() => {
        const { clientWidth: width, clientHeight: height } = element;
        if (!width || !height) return;
        const [, lift, fit] = heroPlacement(anchor(), width, height);
        element.style.setProperty("--fit", fit.toFixed(3));
        element.style.setProperty("--lift", lift.toFixed(3));
      });
    };
    seat();
    addEventListener("resize", seat, { passive: true });
    document.fonts?.ready.then(seat);

    let stop: (() => void) | undefined;
    let cancelled = false;
    let timer = 0;
    function begin() {
      if (cancelled || stop || motion.matches || !element) return;
      // Hardware WebGL 2 only: software rendering keeps the poster.
      const probe = document.createElement("canvas");
      const context = probe.getContext("webgl2", { failIfMajorPerformanceCaveat: true });
      if (!context) return;
      context.getExtension("WEBGL_lose_context")?.loseContext();
      import("./particles").then(
        ({ mount }) => {
          if (cancelled || stop || motion.matches) return;
          try {
            stop = mount(element, {
              stages: Array.from(document.querySelectorAll<HTMLElement>("[data-stage]")),
              anchor,
              onReady: () => setLive(true),
              onFail: end,
            });
          } catch {
            stop = undefined;
          }
        },
        () => undefined,
      );
    }
    function end() {
      stop?.();
      stop = undefined;
      setLive(false);
    }
    function schedule() {
      timer = window.setTimeout(() => {
        if ("requestIdleCallback" in window) requestIdleCallback(begin, { timeout: 1500 });
        else begin();
      }, 120);
    }
    function change() {
      if (motion.matches) end();
      else begin();
    }
    if (document.readyState === "complete") schedule();
    else addEventListener("load", schedule, { once: true });
    motion.addEventListener("change", change);
    return () => {
      cancelled = true;
      clearTimeout(timer);
      cancelAnimationFrame(seating);
      removeEventListener("resize", seat);
      removeEventListener("load", schedule);
      motion.removeEventListener("change", change);
      end();
    };
  }, []);
  return (
    <div className="field" ref={host} data-live={live || undefined} aria-hidden="true">
      {children}
    </div>
  );
}
