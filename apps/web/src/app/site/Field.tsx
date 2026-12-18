"use client";
import { type ReactNode, useEffect, useRef, useState } from "react";

// Loads the WebGL field after the page has painted. The poster stays for reduced motion,
// software-only WebGL and failed loads.
export function Field({ children }: { children: ReactNode }) {
  const host = useRef<HTMLDivElement>(null);
  const [live, setLive] = useState(false);
  useEffect(() => {
    const element = host.current;
    if (!element) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let stop: (() => void) | undefined;
    let cancelled = false;
    let timer = 0;
    function begin() {
      if (cancelled || stop || motion.matches) return;
      const probe = document.createElement("canvas");
      const context = probe.getContext("webgl", { failIfMajorPerformanceCaveat: true });
      if (!context) return;
      context.getExtension("WEBGL_lose_context")?.loseContext();
      import("./particles").then(
        ({ mount }) => {
          if (cancelled || stop || motion.matches || !element) return;
          try {
            stop = mount(element, () => setLive(true));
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
      removeEventListener("load", schedule);
      motion.removeEventListener("change", change);
      end();
    };
  }, []);
  return (
    <div className="nx-field" ref={host} data-live={live || undefined} aria-hidden="true">
      {children}
    </div>
  );
}
