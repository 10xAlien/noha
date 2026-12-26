"use client";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { story } from "@/noha/lanes";

// The landing's particle field. The brain in the hero above pours into its four waves, so while
// motion is allowed the field stays over the hero as well, unseen until the last points arrive.
// Its still (the children) stands in for reduced motion, software-only WebGL and failed loads;
// three.js loads once the page is idle.
export function Field({ children }: { children: ReactNode }) {
  const host = useRef<HTMLDivElement>(null);
  const [live, setLive] = useState(false);
  const [held, hold] = useState(false);
  useEffect(() => {
    const element = host.current;
    if (!element) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let stop: (() => void) | undefined;
    let cancelled = false;
    let timer = 0;
    function begin() {
      if (cancelled || stop || motion.matches || !element) return;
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
    function schedule() {
      timer = window.setTimeout(() => {
        if ("requestIdleCallback" in window) requestIdleCallback(begin, { timeout: 1500 });
        else begin();
      }, 120);
    }
    function end() {
      stop?.();
      stop = undefined;
      setLive(false);
    }
    /** The shell shows and hides the field as its brain pours. */
    function follow(on: boolean) {
      story.field = on ? element : null;
      if (element) element.style.opacity = on ? "0" : "";
      hold(on);
    }
    function change() {
      follow(!motion.matches);
      if (motion.matches) end();
      else begin();
    }
    follow(!motion.matches);
    if (document.readyState === "complete") schedule();
    else addEventListener("load", schedule, { once: true });
    motion.addEventListener("change", change);
    return () => {
      cancelled = true;
      clearTimeout(timer);
      removeEventListener("load", schedule);
      motion.removeEventListener("change", change);
      follow(false);
      end();
    };
  }, []);
  return (
    <div className="field-run" data-held={held || undefined}>
      <div className="field" ref={host} data-live={live || undefined} aria-hidden="true">
        {children}
      </div>
    </div>
  );
}
