"use client";
import { useEffect, useId, useRef, useState } from "react";
import { Icon, Logo, nav, type SitePage, Start } from "./kit";

// Disable JS-only actions until their event handlers are attached.
export function useInteractive() {
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []);
  return ready;
}

export function MarketingNav({ page }: { page?: SitePage }) {
  const ready = useInteractive();
  const popup = useRef<HTMLDialogElement>(null);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const check = () => setScrolled(window.scrollY > 8);
    check();
    window.addEventListener("scroll", check, { passive: true });
    return () => window.removeEventListener("scroll", check);
  }, []);
  const links = Object.entries(nav)
    .filter(([href]) => href !== "faq")
    .map(([href, label]) => (
      <a key={href} href={`/site/${href}`} aria-current={page === href ? "page" : undefined}>
        {label}
        <Icon name="arrow-right" />
      </a>
    ));
  return (
    <header className={scrolled ? "site-nav-wrap scrolled" : "site-nav-wrap"}>
      <nav aria-label="Main" className="site-nav">
        <Logo />
        <div className="site-links">{links}</div>
        <div className="site-actions">
          <Start />
          <button
            type="button"
            aria-label="Open menu"
            disabled={!ready}
            onClick={() => {
              popup.current?.showModal();
              popup.current?.querySelector<HTMLAnchorElement>("nav a")?.focus();
            }}
          >
            <Icon name="menu" />
          </button>
        </div>
      </nav>
      <dialog ref={popup} aria-label="Menu" className="site-menu">
        <div className="site-between">
          <Logo />
          <button type="button" aria-label="Close menu" onClick={() => popup.current?.close()}>
            <Icon name="close" />
          </button>
        </div>
        <nav aria-label="Mobile">{links}</nav>
        <small>Stellar testnet · no real funds</small>
        <Start />
      </dialog>
    </header>
  );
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
    const steps = Array.from(document.querySelectorAll(".site-step"));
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
  return (
    <nav className="site-rail" aria-label="On this page">
      <small>On this page</small>
      {labels.map((label, i) => (
        <a href={`#step-${i + 1}`} key={label} aria-current={current === i ? "step" : undefined}>
          {label}
        </a>
      ))}
    </nav>
  );
}
