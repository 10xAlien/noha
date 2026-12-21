import type { CSSProperties } from "react";
import { heroTraces, miniTraces, prints } from "./mind";

// Seeded drawings, rendered once on the server. None of them is a reading.
const traces = heroTraces();
const mini = miniTraces();
const rings = prints();

/** Four channel traces behind the hero's particle form, sliding left in a loop. */
export function HeroTraces() {
  return (
    <div className="hero__traces" aria-hidden="true">
      {traces.map(({ name, line, events }, i) => (
        <div className="trace" style={{ "--i": i } as CSSProperties} key={name}>
          <span className="trace__label mono">{name}</span>
          <svg
            className="trace__svg"
            viewBox="0 0 2400 100"
            preserveAspectRatio="none"
            focusable="false"
            aria-hidden="true"
          >
            <defs>
              <path id={`trace-${name}`} vectorEffect="non-scaling-stroke" d={line} />
            </defs>
            <use href={`#trace-${name}`} className="trace__casing" />
            <use href={`#trace-${name}`} className="trace__line" />
            <path className="trace__event" vectorEffect="non-scaling-stroke" d={events} />
          </svg>
        </div>
      ))}
    </div>
  );
}

/** The enrollment card's four small traces. */
export function MiniTraces() {
  return (
    <div className="device__traces">
      {mini.map(({ name, d }) => (
        <div className="mini" key={name}>
          <span className="mono">{name}</span>
          <svg viewBox="0 0 300 40" preserveAspectRatio="none" focusable="false" aria-hidden="true">
            <path vectorEffect="non-scaling-stroke" d={d} />
          </svg>
        </div>
      ))}
    </div>
  );
}

/** The enrolled rings in ink under a later reading in the accent. */
export function Print({ who }: { who: "owner" | "other" }) {
  return (
    <svg className="print__svg" viewBox="-300 -300 600 600" focusable="false" aria-hidden="true">
      <g className="print__enrolled">
        {rings.enrolled.map((d, i) => (
          <path d={d} key={rings.labels[i]?.name} />
        ))}
      </g>
      <g className="print__reading">
        {rings[who].map((d, i) => (
          <path d={d} key={rings.labels[i]?.name} />
        ))}
      </g>
      {who === "owner" && (
        <g className="print__labels">
          {rings.labels.map(({ name, x, y }) => (
            <text x={x} y={y} key={name}>
              {name}
            </text>
          ))}
        </g>
      )}
    </svg>
  );
}

/** One channel running under a page's head. */
export function PageTrace({ channel }: { channel: number }) {
  const { name, line, events } = traces[channel] ?? traces[0];
  return (
    <div className="page-head__trace" aria-hidden="true">
      <div className="trace" style={{ "--i": channel } as CSSProperties}>
        <span className="trace__label mono">{name}</span>
        <svg
          className="trace__svg"
          viewBox="0 0 2400 100"
          preserveAspectRatio="none"
          focusable="false"
          aria-hidden="true"
        >
          <path className="trace__line" vectorEffect="non-scaling-stroke" d={line} />
          <path className="trace__event" vectorEffect="non-scaling-stroke" d={events} />
        </svg>
      </div>
    </div>
  );
}
