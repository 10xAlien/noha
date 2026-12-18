"use client";
import { type ReactNode, useEffect, useRef } from "react";

// Each scene pins once its last line is on screen and the next one slides over it.
// --stick lets a scene taller than the viewport scroll to its end before it pins;
// --cover is how much of the viewport the next scene already covers. Reduced motion keeps
// the page in plain document flow.
export function Deck({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const deck = ref.current;
    if (!deck) return;
    const scenes = Array.from(deck.children) as HTMLElement[];
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    function measure() {
      for (const scene of scenes)
        scene.style.setProperty("--stick", `${Math.min(0, innerHeight - scene.offsetHeight)}px`);
    }
    function paint() {
      frame = 0;
      scenes.forEach((scene, i) => {
        const next = scenes[i + 1];
        const top = next ? next.getBoundingClientRect().top : innerHeight;
        scene.style.setProperty(
          "--cover",
          Math.min(1, Math.max(0, 1 - top / innerHeight)).toFixed(3),
        );
      });
    }
    function queue() {
      if (!frame) frame = requestAnimationFrame(paint);
    }
    function refresh() {
      measure();
      queue();
    }
    const sizes = new ResizeObserver(refresh);
    function apply() {
      cancelAnimationFrame(frame);
      frame = 0;
      removeEventListener("scroll", queue);
      removeEventListener("resize", refresh);
      sizes.disconnect();
      if (motion.matches) {
        delete deck?.dataset.stacked;
        for (const scene of scenes) scene.style.removeProperty("--cover");
        return;
      }
      if (deck) deck.dataset.stacked = "";
      for (const scene of scenes) sizes.observe(scene);
      addEventListener("scroll", queue, { passive: true });
      addEventListener("resize", refresh);
      refresh();
    }
    apply();
    motion.addEventListener("change", apply);
    return () => {
      motion.removeEventListener("change", apply);
      cancelAnimationFrame(frame);
      removeEventListener("scroll", queue);
      removeEventListener("resize", refresh);
      sizes.disconnect();
    };
  }, []);
  return (
    <div className="nx-deck" ref={ref}>
      {children}
    </div>
  );
}
