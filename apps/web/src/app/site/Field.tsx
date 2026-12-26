"use client";
import { type ReactNode, useEffect, useRef, useState } from "react";

// The landing's particle field, under the hero. Its still (the children) is the first paint and
// stays for reduced motion, software-only WebGL and failed loads. three.js loads with the first
// scroll towards it, so nothing competes with the hero's own drawing.
export function Field({ children }: { children: ReactNode }) {
  const host = useRef<HTMLDivElement>(null);
  const [live, setLive] = useState(false);
  useEffect(() => {
    const element = host.current;
    if (!element) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let stop: (() => void) | undefined;
    let cancelled = false;
    let near = false;
    function begin() {
      if (!near || cancelled || stop || motion.matches || !element) return;
      // Hardware WebGL 2 only: software rendering keeps the still.
      const probe = document.createElement("canvas");
      const context = probe.getContext("webgl2", { failIfMajorPerformanceCaveat: true });
      if (!context) return;
      context.getExtension("WEBGL_lose_context")?.loseContext();
      import("./particles").then(
        ({ mount }) => {
          if (cancelled || stop || motion.matches) return;
          try {
            stop = mount(element, {
              beats: Array.from(document.querySelectorAll<HTMLElement>("[data-stage]")),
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
    function change() {
      if (motion.matches) end();
      else begin();
    }
    // The stage starts right under the fold, so the margin keeps its bare edge from counting.
    const watcher = new IntersectionObserver(
      ([entry]) => {
        if (!entry?.isIntersecting) return;
        watcher.disconnect();
        near = true;
        begin();
      },
      { rootMargin: "0px 0px -8px" },
    );
    watcher.observe(element);
    motion.addEventListener("change", change);
    return () => {
      cancelled = true;
      watcher.disconnect();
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
