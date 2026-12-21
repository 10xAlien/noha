"use client";
import { useEffect, useId, useRef, useState } from "react";
import { Icon } from "./kit";

// Disable JS-only actions until their event handlers are attached.
export function useInteractive() {
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []);
  return ready;
}

// Rises sections into view as they scroll in. Only what starts below the fold waits, so
// nothing on screen hides after the page loads; reduced motion skips it.
export function Reveal() {
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!("IntersectionObserver" in window)) return;
    const below = (el: Element) => el.getBoundingClientRect().top > innerHeight;
    const watcher = new IntersectionObserver(
      (entries) => {
        for (const { isIntersecting, target } of entries) {
          if (!isIntersecting) continue;
          target.classList.add("is-in");
          target.classList.remove("pending");
          watcher.unobserve(target);
        }
      },
      { rootMargin: "0px 0px -12% 0px", threshold: 0.08 },
    );
    for (const el of document.querySelectorAll("[data-reveal]")) {
      if (!below(el)) continue;
      el.classList.add("reveal");
      watcher.observe(el);
    }
    // The manifesto's echo opens once the title is in view.
    for (const el of document.querySelectorAll("[data-echoes]")) {
      if (!below(el)) continue;
      el.classList.add("pending");
      watcher.observe(el);
    }
    return () => watcher.disconnect();
  }, []);
  return null;
}

export function CodeBlock({ language, code }: { language: string; code: string }) {
  const ready = useInteractive();
  const [message, setMessage] = useState("");
  const field = useRef<HTMLElement>(null);
  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setMessage("Copied");
    } catch {
      if (field.current) window.getSelection()?.selectAllChildren(field.current);
      setMessage("Select and copy the code");
    }
  }
  return (
    <div className="site-code">
      <div className="site-between">
        <small>{language}</small>
        <button type="button" disabled={!ready} aria-label={`Copy ${language}`} onClick={copy}>
          <span role="status">{message}</span>
          <Icon name={message === "Copied" ? "check" : "copy"} />
        </button>
      </div>
      <pre>
        <code ref={field}>{code}</code>
      </pre>
    </div>
  );
}
export function FAQItem({
  question,
  answer,
  initial,
}: {
  question: string;
  answer: string;
  initial: boolean;
}) {
  const ready = useInteractive();
  const [open, setOpen] = useState(initial);
  const id = useId();
  return (
    <div className="site-faq">
      <h3>
        <button
          type="button"
          disabled={!ready}
          aria-controls={id}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {question}
          <Icon name="caret-down" />
        </button>
      </h3>
      <p id={id} hidden={!open}>
        {answer}
      </p>
    </div>
  );
}

export function StoryRail({ labels }: { labels: string[] }) {
  const [current, setCurrent] = useState(0);
  useEffect(() => {
    const steps = Array.from(document.querySelectorAll("[data-step]"));
    // The reading line stays below the nav even for steps taller than the viewport.
    function follow() {
      const index = steps.findLastIndex(
        (el) => el.getBoundingClientRect().top <= innerHeight * 0.4,
      );
      setCurrent(Math.max(0, index));
    }
    follow();
    window.addEventListener("scroll", follow, { passive: true });
    window.addEventListener("resize", follow);
    return () => {
      window.removeEventListener("scroll", follow);
      window.removeEventListener("resize", follow);
    };
  }, []);
  // On narrow screens the rail scrolls sideways: keep the current step in it.
  const rail = useRef<HTMLElement>(null);
  useEffect(() => {
    const nav = rail.current;
    const link = nav?.querySelectorAll("a")[current];
    if (!nav || !link || nav.scrollWidth <= nav.clientWidth) return;
    nav.scrollTo({ left: link.offsetLeft - (nav.clientWidth - link.offsetWidth) / 2 });
  }, [current]);
  return (
    <nav className="site-rail" aria-label="On this page" ref={rail}>
      <p className="mono">On this page</p>
      {labels.map((label, i) => (
        <a href={`#step-${i + 1}`} key={label} aria-current={current === i ? "step" : undefined}>
          {label}
        </a>
      ))}
    </nav>
  );
}
