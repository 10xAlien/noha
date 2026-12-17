"use client";
import type { ButtonHTMLAttributes, CSSProperties, HTMLAttributes, ReactNode } from "react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { channels, shorten, useApp } from "@/lib/app";
import { animateContours, contour, sampleContour } from "@/lib/contours";

type Tone = "present" | "challenge" | "locked" | "info" | "neutral";
export function Icon({ name, size = "md" }: { name: string; size?: "sm" | "md" | "lg" }) {
  const group = name === "xlm" || name === "usdc" ? "assets" : "solar";
  return (
    <i
      aria-hidden
      className={`noha-icon ${size}`}
      style={{ "--asset": `url(/ui/icons/${group}/${name}.svg)` } as CSSProperties}
    />
  );
}
export function Logo() {
  return (
    <a className="logo-mark" href="/site" title="Noha home">
      <i />
      <span>
        noha{" "}
        <small>
          mind ·{" "}
          <span lang="ar" dir="rtl">
            نُهى
          </span>
        </small>
      </span>
    </a>
  );
}
export function GlassPanel({
  raised,
  className = "",
  ...props
}: HTMLAttributes<HTMLDivElement> & { raised?: boolean }) {
  return (
    <div className={["glass-panel", raised ? "raised" : "", className].join(" ")} {...props} />
  );
}
export function Button({
  variant = "secondary",
  icon,
  className = "",
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  icon?: string;
  variant?: "primary" | "secondary" | "ghost" | "danger";
}) {
  return (
    <button type="button" className={`ui-button ${variant} ${className}`} {...props}>
      {icon && <Icon name={icon} />}
      {children}
    </button>
  );
}
export function Chip({
  tone = "neutral",
  icon,
  children,
}: {
  tone?: Tone;
  icon?: string;
  children: ReactNode;
}) {
  return (
    <span className={`tag tone-${tone}`}>
      {icon && <Icon name={icon} size="sm" />}
      {children}
    </span>
  );
}
export function ModeChip({ testnet = false }: { testnet?: boolean }) {
  const { latest, mode, vault, connection } = useApp();
  const label =
    mode === "replay"
      ? "REPLAYED"
      : (mode?.toUpperCase() ?? (connection === "connecting" ? "CONNECTING" : "OFFLINE"));
  const [show, setShow] = useState(false);
  return (
    <button
      type="button"
      data-focus="mode"
      onClick={() => setShow(!show)}
      onBlur={() => setShow(false)}
      aria-expanded={show}
      className={`tag mode ${mode}`}
    >
      <Icon name={mode === "mock" ? "test-tube" : mode === "live" ? "pulse" : "repeat"} size="sm" />
      <span>{label}</span>
      {mode && <small>{testnet ? "Testnet" : "Local"}</small>}
      {show && (
        <span className="mode-info">
          {mode === "replay" && vault && !vault.muse && vault.signal !== "preview"
            ? `${vault.local ? "Your local recordings" : "OpenNeuro ds004148"} · AF7 / AF8 / TP9 / TP10 · ${testnet ? "Stellar testnet signatures" : "Local signatures"}`
            : latest["system.mode"]?.labels.join(" · ") || "Waiting for the engine"}
        </span>
      )}
    </button>
  );
}
export function Dialog({
  label,
  onClose,
  className = "",
  children,
  locked = false,
}: {
  label: string;
  onClose: () => void;
  className?: string;
  children: ReactNode;
  locked?: boolean;
}) {
  const { mode } = useApp();
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const trigger = document.activeElement;
    const element = ref.current;
    element?.showModal();
    return () => {
      element?.close();
      if (trigger instanceof HTMLElement && trigger.isConnected)
        trigger.focus({ preventScroll: true });
    };
  }, []);
  return (
    <dialog
      ref={ref}
      className={`app-dialog ${className}`}
      aria-label={label}
      onCancel={(e) => {
        e.preventDefault();
        if (!locked) onClose();
      }}
      onPointerDown={(e) => {
        if (!locked && e.target === e.currentTarget) onClose();
      }}
    >
      <span className={`dialog-mode tag mode ${mode}`}>
        <Icon name={mode === "mock" ? "test-tube" : "repeat"} size="sm" />
        {mode === "replay" ? "REPLAYED" : (mode?.toUpperCase() ?? "OFFLINE")} · Local
      </span>
      <GlassPanel raised>{children}</GlassPanel>
    </dialog>
  );
}
export function Heading({
  eyebrow,
  title,
  as: Tag = "h3",
}: {
  eyebrow: string;
  title: string;
  as?: "h2" | "h3";
}) {
  return (
    <header className="panel-heading">
      <p>{eyebrow}</p>
      <Tag>{title}</Tag>
    </header>
  );
}
export function DetailRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="row-detail">
      <span>{label}</span>
      <span>{children}</span>
    </div>
  );
}
export function useClock() {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);
  return now;
}
export function TestnetHeartbeat() {
  const { latest, mode } = useApp();
  const beat = latest["chain.heartbeat"];
  const now = useClock();
  if (mode !== "replay" || !beat?.hash || !/^[a-f0-9]{64}$/.test(beat.hash)) return null;
  const left = Math.ceil((beat.lastAt + beat.windowSeconds * 1000 - now) / 1000);
  return (
    <div className="testnet-beat">
      <span>Testnet heartbeat · {left > 0 ? `${left}s left` : "Expired"}</span>
      <a
        href={`https://stellar.expert/explorer/testnet/tx/${beat.hash}`}
        target="_blank"
        rel="noreferrer"
        title={beat.hash}
      >
        {shorten(beat.hash)} <Icon name="arrow-right-up" size="sm" />
      </a>
    </div>
  );
}

export function HeartbeatPulse() {
  const { latest, mode, vault } = useApp();
  const local = mode === "replay";
  const beat = local
    ? vault?.unlockedUntil
      ? { lastAt: vault.unlockedUntil - 90_000, windowSeconds: 90 }
      : undefined
    : latest["chain.heartbeat"];
  const now = useClock();
  const age = beat ? Math.max(0, Math.floor((now - beat.lastAt) / 1000)) : 0;
  const left = beat ? Math.max(0, beat.windowSeconds - age) : 0;
  const fraction = beat ? left / beat.windowSeconds : 0;
  return (
    <div
      className={
        "heartbeat tone-" +
        (!beat ? "neutral" : !left ? "locked" : fraction > 0.25 ? "present" : "challenge")
      }
    >
      <span className="orb" key={beat?.lastAt}>
        <Icon name="heart-pulse" />
      </span>
      <div>
        <p className="sub">{local ? "Local unlock window" : "Presence window"}</p>
        <div className="beat-time">
          {!beat ? (
            local ? (
              "Locked"
            ) : (
              "Unavailable"
            )
          ) : left ? (
            <span>
              Expires in <strong>{left} s</strong>
            </span>
          ) : (
            <span>Expired · Spending paused</span>
          )}
        </div>
        <span className="meter">
          <i style={{ width: `${fraction * 100}%` }} />
        </span>
        <p className="mono-note">
          {local
            ? "90 s · local unlock"
            : beat
              ? `Last beat ${age} s ago`
              : "No heartbeat received"}
        </p>
      </div>
    </div>
  );
}
const traces = [channels[2], channels[3], channels[0], channels[1]].map((key, i) => ({
  key,
  initial: contour(i, 0),
}));

export function Mindprint({
  children,
  quiet = false,
  progress,
}: {
  children?: ReactNode;
  quiet?: boolean;
  progress?: number;
}) {
  const { latest } = useApp();
  const frame = latest["eeg.frame"];
  const bands = latest["eeg.bands"];
  const svg = useRef<SVGSVGElement>(null);
  const target = useRef<number[][]>([]);
  useEffect(() => {
    target.current = traces.map(({ key }) =>
      sampleContour(quiet ? [] : (frame?.channels[key] ?? Object.values(bands?.[key] ?? {}))),
    );
  }, [frame, bands, quiet]);

  useEffect(() => {
    const element = svg.current;
    if (!element) return;
    const lines = element.querySelectorAll("polygon");
    const signal = traces.map(() => sampleContour([]));
    return animateContours(
      element,
      (time, dt) => {
        const blend = 1 - Math.exp(-dt * 9);
        lines.forEach((line, i) => {
          const samples = signal[i];
          for (let j = 0; j < samples.length; j++) {
            samples[j] += (target.current[i][j] - samples[j]) * blend;
          }
          line.setAttribute("points", contour(i, time, samples));
        });
      },
      () =>
        lines.forEach((line, i) => {
          signal[i].fill(0);
          line.setAttribute("points", traces[i].initial);
        }),
    );
  }, []);

  return (
    <div className="print-wrap">
      <svg
        ref={svg}
        aria-hidden
        className="mindprint"
        viewBox="0 0 320 320"
        fill="none"
        stroke="currentColor"
      >
        {traces.map(({ key, initial }, i) => (
          <polygon key={key} points={initial} opacity={quiet ? 0.34 - i * 0.05 : 0.78 - i * 0.15} />
        ))}
        {progress !== undefined && (
          <circle
            cx="160"
            cy="160"
            r="151"
            pathLength="100"
            strokeDasharray={`${progress} 100`}
            transform="rotate(-90 160 160)"
            strokeWidth="2"
          />
        )}
      </svg>
      {children && <div>{children}</div>}
    </div>
  );
}
