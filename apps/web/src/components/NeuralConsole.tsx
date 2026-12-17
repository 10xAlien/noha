"use client";
import type { Bands, Frame } from "@noha/protocol";
import { useEffect, useRef } from "react";
import { formatAmount } from "@/lib/amount";
import { channels, useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { Button, Chip, GlassPanel, Heading, HeartbeatPulse, Icon, useClock } from "./ui";

type Channel = (typeof channels)[number];
export function EEGTrace({
  frame,
  channel,
  off,
}: {
  frame?: Frame;
  channel: Channel;
  off?: boolean;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { frames } = useApp();
  const data = useRef<{ points: number[]; at: number; count: number }>({
    points: [],
    at: 0,
    count: 0,
  });
  const hz = frame?.fs;
  useEffect(() => {
    const samples = frame?.channels[channel] ?? [];
    data.current = {
      points: off
        ? []
        : frames.flatMap((item) => item.channels[channel]).slice(-((hz ?? 0) * 4 + samples.length)),
      at: performance.now(),
      count: samples.length,
    };
  }, [frame, frames, channel, hz, off]);
  useEffect(() => {
    const node = canvas.current,
      ctx = node?.getContext("2d");
    if (!node || !ctx) return;
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let handle = 0,
      prev = -Infinity;
    const draw = (time: number) => {
      handle = requestAnimationFrame(draw);
      if (document.hidden || time - prev < (reduced.matches || !hz ? 1000 : 15)) return;
      prev = time;
      const { points, at, count } = data.current;
      const width = node.clientWidth,
        height = node.clientHeight,
        dpr = window.devicePixelRatio;
      if (!width || !height) return;
      if (node.width !== Math.floor(width * dpr) || node.height !== Math.floor(height * dpr)) {
        node.width = width * dpr;
        node.height = height * dpr;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, width, height);
      const style = getComputedStyle(node);
      ctx.strokeStyle = style.color;
      ctx.lineWidth = parseFloat(style.getPropertyValue("--stroke-trace"));
      ctx.beginPath();
      ctx.moveTo(0, height / 2);
      const size = (hz ?? 1) * 4;
      const shift = reduced.matches
        ? count
        : Math.min(count, Math.max(0, ((time - at) * (hz ?? 0)) / 1000));
      const start = size - points.length + count - shift;
      for (let i = 0; i < points.length; i++) {
        const x = ((i + start) * width) / size;
        if (x > width) break;
        ctx.lineTo(x, height * (0.5 - Math.max(-0.48, Math.min(0.48, points[i] / 35))));
      }
      if (!points.length) ctx.lineTo(width, height / 2);
      ctx.stroke();
    };
    handle = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(handle);
  }, [hz]);
  return (
    <canvas
      className={off ? "trace off" : "trace"}
      ref={canvas}
      aria-label={`${channel} ${off ? "no contact" : frame ? "simulated EEG" : "raw signal unavailable"}`}
    />
  );
}
function Signal() {
  const { latest, mode } = useApp();
  const frame = latest["eeg.frame"],
    quality = latest["eeg.quality"];
  const replay = mode === "replay";
  return (
    <GlassPanel className="signal" data-focus="signal">
      <Heading
        eyebrow="Neural signal"
        title={`${mode === "mock" ? "Mock EEG" : "Contact quality"} · 4 electrodes`}
      />
      <div className="trace-list">
        {channels.map((key) => {
          const q = quality?.perChannel[key],
            off = q !== undefined && q < 0.3;
          return (
            <div className="trace-row" key={key}>
              <div>
                <span className="channel-name">
                  {key}
                  {replay && key.startsWith("TP") ? " proxy" : ""}
                </span>
                <span
                  className={`quality ${off ? "bad" : q === undefined || q < 0.7 ? "fair" : ""}`}
                >
                  {off ? "No contact" : (q?.toFixed(2) ?? "—")}
                </span>
              </div>
              <EEGTrace channel={key} frame={frame} off={off} />
            </div>
          );
        })}
      </div>
      <div className="spread">
        <p className="mono-note">
          {frame
            ? `${frame.fs} Hz · 4 s window`
            : replay
              ? "Raw signal unavailable in replay · T9/T10 proxies"
              : "Raw signal stays on the device"}
        </p>
        <Chip icon={replay ? "repeat" : "test-tube"} tone="info">
          {replay ? "Replayed" : frame ? "Synthetic EEG" : "Summary"}
        </Chip>
      </div>
    </GlassPanel>
  );
}
const bands: Record<keyof Bands, string> = {
  delta: "δ Delta",
  theta: "θ Theta",
  alpha: "α Alpha",
  beta: "β Beta",
  gamma: "γ Gamma",
};
function BandBars() {
  const data = useApp().latest["eeg.bands"];
  const keys = Object.keys(bands) as Array<keyof Bands>;
  const mean = (key: keyof Bands) =>
    channels.reduce((n, c) => n + (data?.[c][key] ?? 0), 0) / channels.length;
  const total = keys.reduce((v, k) => v + mean(k), 0);
  return (
    <GlassPanel className="band-card">
      <Heading eyebrow="Band power" title="Relative power · mean" />
      <div className="bars">
        {keys.map((key) => {
          const power = total ? mean(key) / total : 0;
          return (
            <div key={key}>
              <span className="mono-note">{total ? power.toFixed(2) : "—"}</span>
              <div className="bar">
                <i style={{ height: `${power * 100}%`, background: `var(--color-band-${key})` }} />
              </div>
              <span className="sub">{bands[key]}</span>
            </div>
          );
        })}
      </div>
    </GlassPanel>
  );
}
function ConfidenceRing() {
  const { latest, mode } = useApp();
  const score = latest["auth.score"];
  const off = latest["eeg.quality"]?.overall === 0;
  const percent = score && !off ? Math.round(score.confidence * 100) : undefined;
  const accept = score?.decision === "accept",
    reject = score?.decision === "reject";
  return (
    <GlassPanel className="confidence" data-focus="match">
      <div className={`dial ${accept ? "pass" : ""}`}>
        <svg viewBox="0 0 168 168" fill="none" aria-hidden>
          <circle cx="84" cy="84" r="81" stroke="var(--color-chart-track)" />
          <circle
            cx="84"
            cy="84"
            r="81"
            pathLength="100"
            strokeDasharray={`${percent ?? 0} 100`}
            transform="rotate(-90 84 84)"
            stroke="currentColor"
          />
        </svg>
        <div>
          <strong>
            {percent ?? "—"}
            {percent !== undefined && <sup>%</sup>}
          </strong>
          <p className="sub">Match confidence</p>
        </div>
      </div>
      <Chip
        icon={accept ? "check-circle" : reject ? "close-circle" : "stopwatch"}
        tone={accept ? "present" : reject ? "locked" : "neutral"}
      >
        {!score ? "Unavailable" : accept ? "Accepted" : reject ? "Rejected" : "Pending"}
      </Chip>
      <span className="mono-note">
        {score ? `${score.windows} windows · ` : ""}
        {mode === "mock" ? "Simulated" : "Private match"}
      </span>
    </GlassPanel>
  );
}
function Liveness() {
  const { latest, present, mode, unlock, toast } = useApp();
  const trial = latest["auth.trial"],
    state = latest["presence.state"],
    alert = latest["alertness.state"]?.state;
  const locked = state?.state === "LOCKED";
  return (
    <GlassPanel className="liveness">
      <Heading
        eyebrow={mode === "replay" ? "Recorded EEG" : "Liveness"}
        title={mode === "replay" ? "Local authentication trial" : "Blink challenge"}
      />
      {mode === "mock" ? (
        <>
          <div className="flex-line">
            <span className="orb">
              <Icon name="eye" />
            </span>
            <div>
              <h3>
                {present
                  ? "Blink verified"
                  : locked
                    ? "Waiting for signal"
                    : alert === "drowsy"
                      ? "Approval paused"
                      : "Check presence"}
              </h3>
              <p className="sub">Simulated blink response</p>
            </div>
          </div>
          <div className="spread">
            <button type="button" aria-label="Adjust alertness" onClick={unlock}>
              <Chip
                icon="pulse"
                tone={present ? "present" : alert === "asleep" ? "locked" : "challenge"}
              >
                {alert ?? "Checking"}
              </Chip>
            </button>
            {present ? (
              <Button
                onClick={() => void mock.remove().catch(() => toast("Lock failed"))}
                variant="ghost"
              >
                Remove headset
              </Button>
            ) : (
              <Button variant="primary" onClick={unlock}>
                Unlock
              </Button>
            )}
          </div>
        </>
      ) : (
        <div className="trial" role="status">
          <Chip icon="test-tube" tone={trial?.status === "verified" ? "present" : "neutral"}>
            {trial?.status ?? "Unavailable"}
          </Chip>
          <p>Simulated blink response · local only</p>
          {trial?.finishedAt && (
            <p className="mono-note">Finished {new Date(trial.finishedAt).toLocaleTimeString()}</p>
          )}
        </div>
      )}
    </GlassPanel>
  );
}
function Window() {
  const { beats } = useApp();
  const time = useClock();
  return (
    <GlassPanel className="beat-card" data-focus="heartbeat">
      <HeartbeatPulse />
      <div className="beat-past">
        {beats.map((ts) => (
          <i
            key={ts}
            style={{
              left: `${(1 - (time - ts) / 300000) * 100}%`,
              width: `${Math.min(30, (time - ts) / 1000) / 3}%`,
            }}
          />
        ))}
      </div>
      <div className="spread mono-note">
        <span>−5 min</span>
        <span>now</span>
      </div>
    </GlassPanel>
  );
}
function SmartAccount() {
  const { account, go, present, mode } = useApp();
  return (
    <GlassPanel className="smart" data-focus="account">
      <Heading
        eyebrow="Smart account"
        title={mode === "mock" ? "Mock account" : "Stellar testnet"}
      />
      <span className="account-id">{account?.credentialId ?? "Account unavailable"}</span>
      <span className="tag quantum">
        <Icon name="atom" size="sm" />
        {mode === "mock" ? "Simulated" : "Testnet"} <small>ML-DSA</small>
      </span>
      <div className="spread">
        <div className="balance-number">
          {account ? formatAmount(account.balances.XLM ?? "0") : "—"} <small>XLM</small>
        </div>
        <Button
          variant="primary"
          disabled={mode !== "mock" || !account}
          onClick={() => go("send")}
          icon="plain-3"
        >
          {present || mode !== "mock" ? "Send" : "Prepare send"}
        </Button>
      </div>
    </GlassPanel>
  );
}
export function NeuralConsole() {
  const { mode, go, unlock, present } = useApp();
  return (
    <div className={`console-grid ${mode}`}>
      <Signal />
      <ConfidenceRing />
      <BandBars />
      <Liveness />
      <Window />
      <SmartAccount />
      <Button
        className="send-mobile"
        icon="plain-3"
        variant="primary"
        disabled={mode !== "mock"}
        onClick={() => (present ? go("send") : unlock())}
      >
        {mode === "mock"
          ? present
            ? "Send with your mind"
            : "Unlock to send"
          : "Payments unavailable"}
      </Button>
    </div>
  );
}
