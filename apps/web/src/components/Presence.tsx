"use client";
import type { Alertness } from "@noha/protocol";
import { useEffect, useState } from "react";
import { channels, useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { vaultApi } from "@/lib/vault";
import { Button, Chip, Dialog, HeartbeatPulse, Icon } from "./ui";

export function presenceName(state?: string) {
  switch (state) {
    case "PRESENT":
      return "Present";
    case "ACQUIRING":
      return "Acquiring";
    case "CHALLENGE":
      return "Challenge";
    case "DEGRADED":
      return "Degraded";
    default:
      return "Locked";
  }
}
export function PresencePill() {
  const { latest, mode, unlock, present, connection, vault } = useApp();
  const alert = latest["alertness.state"]?.state;
  const state = latest["presence.state"];
  const reason = state?.reason?.replaceAll("_", " ");
  const tone = present
    ? "present"
    : mode === "replay"
      ? vault?.account
        ? "locked"
        : "neutral"
      : state?.state === "LOCKED"
        ? "locked"
        : state?.state === "ACQUIRING"
          ? "neutral"
          : "challenge";
  const title =
    mode === "replay"
      ? !vault
        ? "Read only"
        : present
          ? "Vault unlocked"
          : vault?.account
            ? "Vault locked"
            : "Set up vault"
      : presenceName(state?.state);
  const hint =
    connection !== "online"
      ? "Engine offline"
      : mode === "replay"
        ? alert && alert !== "awake"
          ? `${alert} · approval paused`
          : !vault
            ? "Start make demo"
            : present
              ? "Manage vault"
              : vault?.account
                ? "Return recording"
                : "Enroll with EEG"
        : alert && alert !== "awake"
          ? `${alert} · approval paused`
          : present
            ? "Awake · heartbeat live"
            : (reason ?? "Reading your signal…");
  return (
    <button
      className={`pill tone-${tone}`}
      type="button"
      onClick={unlock}
      disabled={mode !== "mock" && !vault}
      aria-haspopup="dialog"
    >
      <span className="orb">
        <Icon
          name={
            present
              ? "lock-keyhole-minimalistic-unlocked"
              : tone === "challenge"
                ? "danger-triangle"
                : "lock-keyhole-minimalistic"
          }
        />
      </span>
      <span aria-live="polite">
        <b>{title}</b>
        <span>{hint}</span>
      </span>
    </button>
  );
}
export function PresencePanel({ close }: { close: () => void }) {
  const { latest, present, toast } = useApp();
  const [phase, setPhase] = useState<"signal" | "blink" | null>(null);
  const presence = latest["presence.state"],
    alert = latest["alertness.state"]?.state;
  const weak = presence?.reason === "poor_contact";
  useEffect(() => {
    if (!phase) return;
    if (alert !== "awake") {
      setPhase(null);
      return;
    }
    const tid = setTimeout(() => {
      if (phase === "signal") setPhase("blink");
      else
        mock
          .challenge()
          .catch(() => toast("Signal check stopped"))
          .finally(() => setPhase(null));
    }, 1200);
    return () => clearTimeout(tid);
  }, [alert, phase, toast]);
  const title =
    phase === "signal"
      ? "Checking signal"
      : phase
        ? "Blink on cue"
        : weak
          ? "Signal weak"
          : presenceName(presence?.state);
  const subtitle =
    phase === "signal"
      ? "Hold still, eyes open"
      : phase
        ? "Simulated blink response"
        : weak
          ? "Adjust the right ear sensor"
          : present
            ? "It’s you · spending on"
            : alert !== "awake"
              ? "Return to Awake to unlock"
              : "Confirm your presence to spend";
  return (
    <Dialog label="Presence" className="presence-panel" onClose={close}>
      <div className="flex-line">
        <span className="orb">
          <Icon name={present ? "check-circle" : "pulse"} size="lg" />
        </span>
        <div>
          <h2>{title}</h2>
          <p className="sub">{subtitle}</p>
        </div>
      </div>
      {!present && (
        <div className="spread">
          {channels.map((name) => (
            <Chip
              key={name}
              icon="pulse"
              tone={(latest["eeg.quality"]?.perChannel[name] ?? 0) < 0.7 ? "challenge" : "neutral"}
            >
              {name}
            </Chip>
          ))}
        </div>
      )}
      {(present || weak) && <HeartbeatPulse />}
      <WakeSelector
        onSelect={(state) => {
          setPhase(null);
          void mock.alertness(state).catch(() => toast("Alertness unavailable"));
        }}
      />
      {phase ? (
        <Button onClick={() => setPhase(null)}>Cancel</Button>
      ) : (
        <>
          {present ? (
            <Button
              icon="lock-keyhole-minimalistic"
              onClick={() =>
                void mock
                  .remove()
                  .then(close)
                  .catch(() => toast("Lock failed"))
              }
            >
              Lock now
            </Button>
          ) : (
            <Button
              variant="primary"
              icon="face-scan-circle"
              disabled={alert !== "awake"}
              onClick={() => setPhase("signal")}
            >
              Unlock
            </Button>
          )}
          <div className="spread">
            <Button
              variant="ghost"
              onClick={() => void mock.poor().catch(() => toast("Check the mock connection"))}
            >
              Weak contact
            </Button>
            <Button variant="ghost" onClick={close}>
              Done
            </Button>
          </div>
        </>
      )}
    </Dialog>
  );
}

function WakeSelector({
  disabled,
  onSelect,
}: {
  disabled?: boolean;
  onSelect: (state: Alertness["state"]) => void;
}) {
  const alert = useApp().latest["alertness.state"]?.state;
  return (
    <div>
      <p className="sub">Alertness · simulated</p>
      <div className="awake-choice">
        {(["awake", "drowsy", "asleep"] as const).map((state) => (
          <button
            type="button"
            disabled={disabled}
            key={state}
            aria-pressed={state === alert}
            onClick={() => onSelect(state)}
          >
            {state}
          </button>
        ))}
      </div>
    </div>
  );
}

export function useReplayWake() {
  const { mode, latest } = useApp();
  const visible =
    mode === "replay" &&
    latest["system.mode"]?.labels.some((label) => label.includes("Simulated wake"));
  return { visible, paused: visible && latest["alertness.state"]?.state !== "awake" };
}

export function ReplayWake({ disabled }: { disabled?: boolean }) {
  const { visible, paused } = useReplayWake();
  const { refresh } = useApp();
  const [pending, wait] = useState(false);
  const [error, report] = useState("");
  if (!visible) return null;
  async function choose(state: Alertness["state"]) {
    wait(true);
    report("");
    try {
      await vaultApi.alertness(state);
    } catch {
      report("Check the connection and try setting alertness again.");
    } finally {
      refresh();
      wait(false);
    }
  }
  return (
    <div className="replay-wake">
      <WakeSelector disabled={pending || disabled} onSelect={choose} />
      {paused && (
        <p className="sub" role="status">
          Heartbeats paused. Choose Awake and unlock with a fresh recording.
        </p>
      )}
      {error && (
        <p className="day-error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
