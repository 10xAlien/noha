import { Chip, GlassPanel, Heading, Icon } from "@/components/ui";
import { channels } from "@/lib/app";
import { contactAdvice, sites } from "@/lib/electrodes";
import s from "./live.module.css";

type Contacts = Record<string, boolean>;
type Sensor = (typeof channels)[number];
export type History = { second: number; ready: Sensor[] }[];
const seconds = 16;

// A second is clear only if every status received in that second agrees.
// Empty seconds stay empty. Stop discards the whole strip.
export function observe(history: History, contact: Contacts, second: number): History {
  const previous = history.at(-1);
  const ready = (previous?.second === second ? previous.ready : channels).filter(
    (key) => contact[key],
  );
  return [
    ...history.filter((x) => x.second > second - seconds && x.second < second),
    { second, ready },
  ];
}

const placements = {
  AF7: { x: 162, y: 54, lead: "M162 54H103" },
  AF8: { x: 258, y: 54, lead: "M258 54H317" },
  TP9: { x: 132, y: 148, lead: "M132 148L120 165H103" },
  TP10: { x: 288, y: 148, lead: "M288 148L300 165H317" },
};

function Headset({ contact }: { contact?: Contacts }) {
  return (
    <div className={s.map}>
      <svg viewBox="0 0 420 220" fill="none" aria-hidden="true">
        <g className={s.guide}>
          <circle cx="210" cy="112" r="104" strokeDasharray="2 6" />
          <path d="M210 40V209 M109 112H311" strokeDasharray="3 5" />
          <path d="M126 98C111 90 108 129 130 135 M294 98C309 90 312 129 290 135" />
          <path
            className={s.outline}
            d="M197 25Q210 1 223 25C275 32 299 77 291 126C283 177 256 202 210 202C164 202 137 177 129 126C121 77 145 32 197 25Z"
          />
          <path d="M132 128Q149 92 210 92T288 128 M210 25Q177 49 177 112T210 202 M210 25Q243 49 243 112T210 202" />
          <path className={s.band} d="M132 148C125 93 129 41 210 41S295 93 288 148" />
        </g>
        <text x="210" y="72" textAnchor="middle">
          FRONT
        </text>
        {channels.map((key) => {
          const { x, y, lead } = placements[key];
          return (
            <g key={key} data-ok={contact?.[key]} className={s.pin}>
              <path d={lead} stroke="currentColor" />
              <circle cx={x} cy={y} r="16" fill="currentColor" opacity=".12" />
              <circle cx={x} cy={y} r="10" stroke="currentColor" />
              <circle cx={x} cy={y} r="5" fill="currentColor" />
            </g>
          );
        })}
      </svg>
      <ul aria-label="Electrode positions">
        {channels.map((key) => (
          <li key={key} data-ok={contact?.[key]}>
            <b>{key}</b>
            <small>{sites[key]}</small>
            <span>{!contact ? "Offline" : contact[key] ? "Good" : "Check"}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function HistoryStrip({ history }: { history: History }) {
  const now = history.at(-1)?.second;
  if (now === undefined) return null;
  const timeline = Array.from({ length: seconds }, (_, i) => now - seconds + 1 + i);
  return (
    <figure className={s.history} aria-label="Recent electrode contact">
      <figcaption className={s.row}>
        <b>Contact history</b>
        <small>Last {seconds} seconds</small>
      </figcaption>
      {channels.map((key) => (
        <div className={s.track} key={key}>
          <span>{key}</span>
          {timeline.map((second) => {
            const good = history.find((x) => x.second === second)?.ready.includes(key);
            return <i key={second} data-ok={good} aria-hidden="true" />;
          })}
          <span className={s.readerOnly}>
            Good throughout {history.filter((x) => x.ready.includes(key)).length} of{" "}
            {history.length} observed seconds
          </span>
        </div>
      ))}
      <div className={s.legend}>
        <span data-ok="true">Good</span>
        <span data-ok="false">Check</span>
        <span>No reading</span>
      </div>
    </figure>
  );
}

const vigilance = {
  unknown: "Keep your eyes open. Approval needs two consecutive 30-second awake readings.",
  awake: "Awake readings allow the identity and blink checks to proceed.",
  drowsy: "Approval paused. Rest, then wait for two consecutive awake readings.",
  asleep: "Signing blocked. Resume only when awake and the headset has a fresh signal.",
};

export function Signal({
  contact,
  history,
  attention,
  missing,
}: {
  contact?: Contacts;
  history: History;
  attention: keyof typeof vigilance;
  missing: Sensor[];
}) {
  const ready = !!contact && !missing.length;
  return (
    <GlassPanel className={`${s.panel} ${s.signal}`}>
      <div className={s.row}>
        <Heading as="h2" eyebrow="Headset fit" title="Electrode contact" />
        <Chip
          icon={ready ? "check-circle" : "headphones-round"}
          tone={ready ? "present" : contact ? "challenge" : "neutral"}
        >
          {contact ? `${channels.length - missing.length} of 4 ready` : "Offline"}
        </Chip>
      </div>
      <Headset contact={contact} />
      <div className={s.advice} role="status" data-ok={contact && ready}>
        <Icon name={ready ? "check-circle" : "headphones-round"} />
        <div>
          {contact && !ready && <strong>Check {missing.join(" · ")}</strong>}
          {contact
            ? contactAdvice(missing)
            : "Center the band above your eyebrows. Place the ear sensors against your skin."}
        </div>
      </div>
      {contact && <HistoryStrip history={history} />}
      <div className={s.wake}>
        <div className={s.row}>
          <b>Alertness estimate</b>
          <Chip
            icon={attention === "asleep" ? "lock-keyhole-minimalistic" : "eye"}
            tone={
              attention === "awake"
                ? "present"
                : attention === "asleep"
                  ? "locked"
                  : contact
                    ? "challenge"
                    : "neutral"
            }
          >
            {contact ? attention : "Waiting"}
          </Chip>
        </div>
        <p role="status">
          {contact
            ? vigilance[attention]
            : "Approval needs four clean channels and two consecutive 30-second awake readings."}
        </p>
      </div>
    </GlassPanel>
  );
}
