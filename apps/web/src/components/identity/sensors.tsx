import type { ContactQuality, EnrollmentQuality } from "@noha/protocol";
import { Button } from "@/components/ui";
import { channels as points, useApp } from "@/lib/app";
import { sites } from "@/lib/electrodes";
import { mock } from "@/lib/engine";
import { Notice } from "./layout";

function state(value?: number) {
  return value === undefined
    ? "Unavailable"
    : value < 0.3
      ? "No contact"
      : value < 0.7
        ? "Adjust"
        : "Good";
}

function Electrode({ quality }: { quality?: number }) {
  return <span className="id-electrode" data-state={state(quality)} />;
}

export function HeadMap({
  quality,
  check,
}: {
  quality?: ContactQuality;
  check?: EnrollmentQuality;
}) {
  return (
    <div className="id-head" aria-hidden="true">
      <span>Front</span>
      {points.map((key) => (
        <div key={key} className={key}>
          {check ? (
            <IntervalMarker check={check} channel={key} />
          ) : (
            <Electrode quality={quality?.[key]} />
          )}
          <div>
            {key}
            <small>
              {check
                ? `${check.perChannel[key]}/${check.total}`
                : (quality?.[key].toFixed(2) ?? "—")}
            </small>
          </div>
        </div>
      ))}
    </div>
  );
}

function IntervalMarker({
  check,
  channel,
}: {
  check: EnrollmentQuality;
  channel: keyof ContactQuality;
}) {
  return (
    <span
      className="id-electrode"
      data-state={check.perChannel[channel] >= check.required ? "Good" : "Adjust"}
    />
  );
}

export function RecordingSensors({ check }: { check: EnrollmentQuality }) {
  return (
    <div className="id-sensors">
      {points.map((key) => (
        <div className="id-sensor" key={key}>
          <IntervalMarker check={check} channel={key} />
          <span className="id-copy">
            {key}
            <small>{sites[key]}</small>
          </span>
          <progress
            aria-label={`${key} usable intervals`}
            value={check.perChannel[key]}
            max={check.total}
          />
          <span>
            {check.perChannel[key]}/{check.total}
          </span>
          <strong>{check.perChannel[key] >= check.required ? "Pass" : "Low"}</strong>
        </div>
      ))}
    </div>
  );
}

export function RecordingSummary({
  check,
  muse,
  local,
}: {
  check: EnrollmentQuality;
  muse: boolean;
  local: boolean;
}) {
  const low = points.filter((key) => check.perChannel[key] < check.required);
  const enough = Math.min(check.first, check.second) >= check.required;
  return (
    <div className="id-recording-summary">
      <div className="spread">
        {[check.first, check.second].map((count, i) => {
          const name = muse ? (i ? "Recording B" : "Recording A") : `Reading ${i + 1}`;
          const deficit = check.required - count;
          return (
            <div key={name} data-low={deficit > 0}>
              <strong>{name}</strong>
              <span>
                {count}/{check.total} clean
              </span>
              {deficit > 0 && <span>{deficit} short</span>}
            </div>
          );
        })}
      </div>
      {!enough && (
        <Notice error>
          {low.length
            ? `Below the minimum on ${low.join(", ")}. `
            : "Individual sensors passed, but too few intervals were clean on all four at once. "}
          {local
            ? "Restart the engine with a new pair of visits."
            : "Choose another participant and check both recordings."}
        </Notice>
      )}
    </div>
  );
}

export function useSignal() {
  const { latest } = useApp();
  const quality = latest["eeg.quality"]?.perChannel;
  const weak = points.filter((k) => state(quality?.[k]) !== "Good");
  const locked = latest["presence.state"]?.reason === "headset_off";
  const valid = weak.length === 0 && !locked && latest["presence.state"]?.reason !== "poor_contact";
  const stage = {
    label: "Signal check",
    meta: "Synthetic contact",
    visual: <HeadMap quality={quality} />,
    caption: `${points.length - weak.length} of ${points.length} sensors good`,
    note: weak.length ? weak.join(" · ") : "Ready to check it’s you",
  };
  return { stage, valid };
}

type Actions = { busy: boolean; run: (cb: () => Promise<unknown>) => void };
export function Sensors({ busy, run }: Actions) {
  const { latest } = useApp();
  const { valid } = useSignal();
  const q = latest["eeg.quality"]?.perChannel;
  return (
    <div className="id-sensors">
      {points.map((key) => (
        <div key={key} className="id-sensor">
          <Electrode quality={q?.[key]} />
          <span className="id-copy">
            {key}
            <small>{sites[key]}</small>
          </span>
          {q && <progress aria-label={`${key} contact`} value={q[key]} />}
          <span>{q?.[key].toFixed(2) ?? "—"}</span>
          <strong>{state(q?.[key])}</strong>
        </div>
      ))}
      <div className="id-tools">
        {valid ? (
          <>
            <Button variant="ghost" disabled={busy} onClick={() => run(mock.poor)}>
              Test weak contact
            </Button>
            <Button variant="ghost" disabled={busy} onClick={() => run(mock.remove)}>
              Disconnect
            </Button>
          </>
        ) : (
          <>
            <Notice>Adjust the band at each weak contact.</Notice>
            <Button disabled={busy} onClick={() => run(mock.challenge)}>
              Reconnect
            </Button>
          </>
        )}
      </div>
    </div>
  );
}

function Trace({ samples }: { samples: number[] }) {
  const scale = Math.max(...samples.map(Math.abs), 1);
  return (
    <svg aria-hidden="true" viewBox="0 0 360 42" preserveAspectRatio="none">
      <polyline
        points={samples
          .map((y, i) => `${(360 * i) / Math.max(1, samples.length - 1)},${21 + (12 * y) / scale}`)
          .join(" ")}
        fill="none"
        stroke="currentColor"
      />
    </svg>
  );
}

export function Preview({ frontal = false }: { frontal?: boolean }) {
  const { latest } = useApp();
  const frame = latest["eeg.frame"];
  return (
    <div className="id-preview">
      {(frontal ? points.slice(0, 2) : points).map((key) => (
        <div key={key}>
          {key}
          <Trace samples={frame?.channels[key] ?? []} />
        </div>
      ))}
    </div>
  );
}
