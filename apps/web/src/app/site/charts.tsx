import { Icon, Receipt } from "./kit";

export function Traces() {
  return (
    <div className="site-traces">
      {["AF7", "AF8", "TP9", "TP10"].map((channel) => (
        <div key={channel}>
          <code>{channel}</code>
          <span aria-hidden="true" />
        </div>
      ))}
    </div>
  );
}
export function Signal() {
  return (
    <div className="site-panel site-stack">
      <div className="site-between">
        <span>Four channels · EEG</span>
        <span className="site-tag">
          <Icon name="pulse" />
          MOCK · Local
        </span>
      </div>
      <Traces />
      <div className="site-bands">
        <div>
          {["δ Delta", "θ Theta", "α Alpha", "β Beta", "γ Gamma"].map((band, i) => (
            <div key={band}>
              <span style={{ "--power": `${[2, 3, 8, 4, 1][i] * 12.5}%` } as React.CSSProperties} />
              {band}
            </div>
          ))}
        </div>
        <p>
          <b>Band power</b>Each bar shows the strength of one frequency band. The engine uses these
          patterns to compare signals.
        </p>
      </div>
    </div>
  );
}
export function Blink() {
  return (
    <div className="site-blink site-stack">
      <div className="site-between">
        <span>Frontal signal · AF7 + AF8</span>
        <small>Simulated</small>
      </div>
      <div aria-hidden="true" className="site-peak">
        <small>Blink 1</small>
      </div>
      <div className="site-between">
        {[0, 1, 2, 3].map((s) => (
          <small key={s}>{s} s</small>
        ))}
      </div>
      <div className="site-between">
        <small>
          Detected<b>1 of 2</b>
        </small>
        <small>
          Capture<b>4.5 s</b>
        </small>
        <small>
          Cue<b>Blink twice</b>
        </small>
      </div>
    </div>
  );
}
export function SignatureMatrix() {
  return (
    <div className="site-panel site-stack">
      <div>
        <small>Same scale · one dot per byte</small>
        <h3>ML-DSA-44 next to Ed25519</h3>
      </div>
      <div className="site-matrix">
        <small>ML-DSA-44 signature · 2,420 bytes</small>
        <small>Ed25519 signature · 64 bytes</small>
      </div>
      <small>Signature lengths in bytes</small>
    </div>
  );
}
export function StatBlock({
  value,
  unit,
  label,
  source,
}: {
  value: string;
  unit?: string;
  label: string;
  source: string;
}) {
  return (
    <div className="site-stat">
      <strong>{value}</strong> {unit}
      <p>{label}</p>
      <small>{source}</small>
    </div>
  );
}
export function HeartbeatPulse({ active }: { active: boolean }) {
  return (
    <div className="site-stack">
      <div className="site-beat">
        <span className="site-orb">
          <Icon name="heart-pulse" />
        </span>
        <div>
          <small>Presence window</small>
          {active ? (
            <>
              Expires in <strong>85 s</strong>
            </>
          ) : (
            <>
              Expired · <b>Spending paused</b>
            </>
          )}
          <meter aria-label="Heartbeat validity" value={active ? 85 : 0} min="0" max="90" />
          <small>Last beat {active ? 5 : 100} s ago</small>
        </div>
      </div>
      {active ? (
        <div className="site-ledgers">
          {["−15 s", "−10 s", "−5 s", "Now", "+5 s"].map((time, i) => (
            <small key={time}>
              <span>{["Closed", "Closed", "Closed", "Current", "Next"][i]}</span>
              {time}
            </small>
          ))}
        </div>
      ) : (
        <div className="site-between">
          <Icon name="plain-3" />
          Refused · no heartbeat <Receipt kind="expired" />
          <Icon name="arrow-right-up" />
        </div>
      )}
    </div>
  );
}
export function DefensePath({
  steps = ["Sensor", "Identity", "Liveness", "Key", "Account"],
}: {
  steps?: string[];
}) {
  const icons: Record<string, string> = {
    Sensor: "headphones-round",
    Signal: "headphones-round",
    You: "face-scan-circle",
    Identity: "face-scan-circle",
    Blink: "eye",
    Liveness: "eye",
    Key: "pen-new-square",
    Account: "shield-check",
  };
  return (
    <div className="site-path">
      {steps.map((step) => (
        <div key={step}>
          <span className="site-orb">
            <Icon name={icons[step]} />
          </span>
          {step}
        </div>
      ))}
    </div>
  );
}
