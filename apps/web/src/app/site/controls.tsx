"use client";
import { useEffect, useId, useRef, useState } from "react";
import { HeartbeatPulse } from "./charts";
import { Icon, Logo, nav, type SitePage, Start, TestnetBadge } from "./kit";

export function MarketingNav({ page }: { page?: SitePage }) {
  const popup = useRef<HTMLDialogElement>(null);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const check = () => setScrolled(window.scrollY > 24);
    check();
    window.addEventListener("scroll", check);
    return () => window.removeEventListener("scroll", check);
  }, []);
  const links = Object.entries(nav)
    .filter(([href]) => href !== "faq")
    .map(([href, label]) => (
      <a key={href} href={`/site/${href}`} aria-current={page === href ? "page" : undefined}>
        {label}
        <Icon name="alt-arrow-right" />
      </a>
    ));
  return (
    <div className="site-nav-wrap">
      <nav aria-label="Main" className={scrolled ? "site-nav scrolled" : "site-nav"}>
        <Logo />
        <div className="site-links">{links}</div>
        <div className="site-actions">
          <TestnetBadge />
          <Start />
          <button
            type="button"
            aria-label="Open menu"
            onClick={() => {
              popup.current?.showModal();
              popup.current?.querySelector<HTMLAnchorElement>("nav a")?.focus();
            }}
          >
            <Icon name="hamburger-menu" />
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
        <small>
          <TestnetBadge /> Stellar testnet · no real funds
        </small>
        <Start />
      </dialog>
    </div>
  );
}

export function CodeBlock({ language, code }: { language: string; code: string }) {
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
        <button type="button" aria-label={`Copy ${language}`} onClick={copy}>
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
  const [open, setOpen] = useState(initial);
  const id = useId();
  return (
    <div className="site-faq">
      <h3>
        <button
          type="button"
          aria-controls={id}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {question}
          <Icon name="alt-arrow-down" />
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
    const observer = new IntersectionObserver(
      (entries) => {
        const hit = entries.find((entry) => entry.isIntersecting);
        if (hit) setCurrent(Number(hit.target.id.slice(5)) - 1);
      },
      { threshold: 0.4 },
    );
    for (const el of document.querySelectorAll(".site-step")) observer.observe(el);
    return () => observer.disconnect();
  }, []);
  return (
    <nav className="site-rail" aria-label="On this page">
      <small>On this page</small>
      {labels.map((label, i) => (
        <a href={`#step-${i + 1}`} key={label} aria-current={current === i ? "step" : undefined}>
          <small>{i < current ? "✓" : `0${i + 1}`}</small>
          {label}
        </a>
      ))}
    </nav>
  );
}
export function PresenceToggle({ initial }: { initial: boolean }) {
  const [wearing, setWearing] = useState(initial);
  return (
    <div className="site-panel site-stack">
      <div className="site-between">
        <button
          type="button"
          role="switch"
          aria-checked={wearing}
          onClick={() => setWearing(!wearing)}
        >
          <i aria-hidden="true" />
          Wearing headset
        </button>
        <div className="site-pill" data-wearing={wearing}>
          <span className="site-orb">
            <Icon
              name={wearing ? "lock-keyhole-minimalistic-unlocked" : "lock-keyhole-minimalistic"}
            />
          </span>
          <span>
            {wearing ? "Present" : "Locked"}
            <span>{wearing ? "Heartbeat active" : "Headset removed"}</span>
          </span>
        </div>
      </div>
      <HeartbeatPulse active={wearing} />
      <p>
        {wearing
          ? "A heartbeat five seconds ago leaves 85 seconds in the spending window. A new heartbeat extends it."
          : "After 90 seconds without a heartbeat, the contract refuses the transfer. Only a fresh signed heartbeat can reopen the window."}
      </p>
    </div>
  );
}
