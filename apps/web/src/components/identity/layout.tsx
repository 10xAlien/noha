import type { ReactNode } from "react";
import { useEffect, useRef } from "react";
import { Button, GlassPanel, Icon, Logo, Mindprint, ModeChip } from "@/components/ui";
import { useApp } from "@/lib/app";

export function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="id-detail">
      <span>{label}</span>
      <strong>{children ?? "Unavailable"}</strong>
    </div>
  );
}

export function Notice({ error = false, children }: { error?: boolean; children: ReactNode }) {
  return (
    <p className="id-notice" role={error ? "alert" : undefined}>
      <Icon name={error ? "close-circle" : "info-circle"} size="sm" />
      {children}
    </p>
  );
}

export function Point({
  icon,
  title,
  detail,
  children,
}: {
  icon: string;
  title: string;
  detail: ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className="id-point">
      <span className="id-medallion">
        <Icon name={icon} />
      </span>
      <span className="id-copy">
        {title}
        <small>{detail}</small>
      </span>
      {children}
    </div>
  );
}

export function ProgressLine({
  title,
  detail,
  done,
  current,
  value,
}: {
  title: string;
  detail: string;
  done?: boolean;
  current?: number;
  value?: string;
}) {
  return (
    <div className="id-step-line" data-active={current !== undefined || done}>
      <span className="id-marker" data-done={done}>
        {done && <Icon name="check" size="sm" />}
      </span>
      <span className="id-copy">
        {title}
        <small>{detail}</small>
        {current !== undefined && <progress aria-label={title} value={current} />}
      </span>
      <span>{value}</span>
    </div>
  );
}

export function Path({ names, current }: { names: "reissue" | "restore"; current: number }) {
  const steps =
    names === "restore"
      ? [
          ["headphones-round", "Signal"],
          ["face-scan-circle", "You"],
          ["eye", "Blink"],
        ]
      : [
          ["face-scan-circle", "You"],
          ["soundwave", "Learn"],
          ["database", "Back up"],
        ];
  return (
    <ol className="id-path">
      {steps.map(([icon, name], i) => (
        <li key={name} aria-current={i === current ? "step" : undefined} data-active={i <= current}>
          <span className="id-medallion">
            <Icon name={icon} />
          </span>
          {name}
        </li>
      ))}
    </ol>
  );
}

export function Visual({
  progress,
  paused,
  complete,
}: {
  progress?: number;
  paused?: boolean;
  complete?: boolean;
}) {
  return (
    <div className="id-visual" data-paused={!!paused} data-complete={!!complete}>
      <Mindprint
        quiet={paused || complete}
        progress={paused ? undefined : progress === undefined ? undefined : progress * 100}
      >
        {progress !== undefined && !paused && (
          <strong>
            {Math.round(progress * 100)}%<small>Learning your signal</small>
          </strong>
        )}
        {(paused || complete) && <Icon name={paused ? "close" : "check"} size="lg" />}
      </Mindprint>
    </div>
  );
}

export function Stepper({ labels, step }: { labels: string[]; step: number }) {
  return (
    <ol className="id-stepper">
      {labels.map((label, i) => (
        <li
          key={label}
          aria-current={step === i + 1 ? "step" : undefined}
          data-state={i + 1 < step ? "done" : i + 1 === step ? "now" : "next"}
        >
          <span className="id-marker" />
          {label}
        </li>
      ))}
    </ol>
  );
}

type StageProps = {
  label: string;
  meta: ReactNode;
  visual: ReactNode;
  caption: ReactNode;
  note: ReactNode;
};
type Props = {
  step: number;
  steps?: string[];
  title: string;
  body: ReactNode;
  stage: StageProps;
  children?: ReactNode;
  footer: ReactNode;
  error?: string;
  busy?: boolean;
  eyebrow?: string;
  display?: boolean;
};
export function Flow({
  step,
  steps = [],
  title,
  body,
  stage,
  footer,
  error,
  busy,
  children,
  eyebrow,
  display,
}: Props) {
  const { vault, pausedStep, startTour } = useApp();
  const h = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (h.current?.textContent === title) {
      window.scrollTo(0, 0);
      h.current.focus({ preventScroll: true });
    }
  }, [title]);
  return (
    <div className="id-flow" data-complete={step > steps.length}>
      <div className="id-header sticky-mode-header">
        <Logo />
        {step > 0 && <Stepper labels={steps} step={step} />}
        {vault?.headset && step === 0 && !busy ? (
          <div className="id-source-switch">
            <a className="ui-button secondary" href="/live?wallet=1">
              <Icon name="headphones-round" />
              Use a live headset
            </a>
            <ModeChip />
          </div>
        ) : (
          <ModeChip />
        )}
      </div>
      <GlassPanel raised className="id-card">
        <aside className="id-stage">
          <div>
            {stage.label}
            <span>{stage.meta}</span>
          </div>
          {stage.visual}
          <div>
            {stage.caption}
            <span>{stage.note}</span>
          </div>
        </aside>
        <div className="id-body" aria-busy={busy}>
          <div className="id-intro">
            <p>{eyebrow ?? `Step ${step} of ${steps.length}`}</p>
            <h1 tabIndex={-1} ref={h} className={display ? "id-display" : undefined}>
              {title}
            </h1>
            <p>{body}</p>
          </div>
          {children}
          {error && <Notice error>{error}</Notice>}
          <div className="id-actions">{footer}</div>
          {!!pausedStep && (
            <Button disabled={busy} variant="ghost" icon="play" onClick={startTour}>
              Resume tour · {pausedStep}/11
            </Button>
          )}
        </div>
      </GlassPanel>
    </div>
  );
}

export function Available({ children }: { children: ReactNode }) {
  const { mode, go, latest } = useApp();
  const awake = latest["alertness.state"]?.state;
  if (mode === "mock" && awake === "awake") return children;
  return (
    <Flow
      step={0}
      title={mode === "mock" ? "Check alertness" : "Account setup"}
      eyebrow="Signal source"
      body={
        mode === "mock"
          ? "Set the mock signal to Awake in the console before continuing."
          : "Run make dev for mock enrollment and recovery. Replay and live recordings stay in the engine."
      }
      stage={{
        label: "Noha",
        meta: "Local engine",
        visual: <Visual />,
        caption: "Neural Console",
        note: "Signal source",
      }}
      footer={
        <Button variant="primary" onClick={() => go("console")}>
          Open the console
        </Button>
      }
    />
  );
}
