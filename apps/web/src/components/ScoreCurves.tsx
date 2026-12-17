"use client";

import { useState } from "react";
import archived from "../../../../ml/metrics/curves.json";
import style from "./score-curves.module.css";
import { GlassPanel, Heading } from "./ui";

const series = archived.series;
type Study = (typeof series)[number];
const methods = ["metric", "reference"] as const;
const names = { metric: "Learned metric", reference: "Fixed features" };
const pct = (rate: number) => `${(100 * rate).toFixed(2)}%`;
const rocTicks = [0, 20, 40, 60, 80, 100].map((n) => [n, n / 100]);

function Curves({ study }: { study: Study }) {
  const [det, setDet] = useState(false);
  const ticks = det ? archived.detTicks : rocTicks;
  const x = (value: number) => 42 + 304 * value;
  const y = (value: number) => 190 - 173 * value;
  const vertical = det ? "False rejects" : "Owner accepts";
  return (
    <figure className={style.figure}>
      <div className={style.row}>
        <h4>{vertical} (%)</h4>
        <div className={style.choice}>
          <button type="button" aria-pressed={!det} onClick={() => setDet(false)}>
            ROC
          </button>
          <button type="button" aria-pressed={det} onClick={() => setDet(true)}>
            DET
          </button>
        </div>
      </div>
      <svg
        viewBox="0 0 370 221"
        role="img"
        aria-label={`${study.seconds}-second ${det ? "detection error trade-off" : "receiver operating characteristic"} curves. Horizontal axis shows false accepts. Vertical axis shows ${vertical.toLowerCase()}. Markers show the frozen cutoffs.`}
      >
        <title>
          {study.seconds} s · {vertical} versus false accepts
        </title>
        {ticks.map(([label, position]) => (
          <g key={label}>
            <line x1={x(position)} x2={x(position)} y1={y(1)} y2={y(0)} />
            <line y1={y(position)} y2={y(position)} x1={x(0)} x2={x(1)} />
            <text textAnchor="middle" x={x(position)} y={211}>
              {label}
            </text>
            <text textAnchor="end" x={33} y={y(position) + 4}>
              {label}
            </text>
          </g>
        ))}
        {methods.map((method) => {
          const row = study[method];
          const coords = ([accepts, rejects, h, v]: number[]) => [
            x(det ? h : accepts / row.impostor),
            y(det ? v : 1 - rejects / row.genuine),
          ];
          const [cx, cy] = coords(row.fixed);
          return (
            <g key={method} className={style[method]}>
              <polyline
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeDasharray={method === "metric" ? undefined : "5 3"}
                points={row.vertices.map((point) => coords(point).join(",")).join(" ")}
              />
              {method === "metric" ? (
                <circle cx={cx} cy={cy} r="5" />
              ) : (
                <rect x={cx - 5} y={cy - 5} width="10" height="10" />
              )}
            </g>
          );
        })}
      </svg>
      <h4>False accepts (%)</h4>
      <figcaption>
        {det
          ? "DET uses a normal probability scale. The chart clips the tails at 0.01% and 99.99%."
          : "ROC shows owner acceptance as the score cutoff changes."}{" "}
        Markers show the frozen cutoffs.
      </figcaption>
    </figure>
  );
}

function Fixed({ study }: { study: Study }) {
  return (
    <div className={style.fixed}>
      <h4>False rejects at the frozen cutoffs</h4>
      {series.map((row) => (
        <div
          className={style.comparison}
          key={row.seconds}
          data-selected={row.seconds === study.seconds}
        >
          <strong>{row.seconds} s</strong>
          {methods.map((method) => {
            const sample = row[method];
            const rate = sample.fixed[1] / sample.genuine;
            return (
              <div className={style[method]} key={method}>
                <span aria-hidden="true">
                  <i style={{ width: pct(rate) }} />
                </span>
                <span className={style.sr}>{names[method]} false rejects</span>
                {pct(rate)}
              </div>
            );
          })}
        </div>
      ))}
      <div className={style.errors} aria-live="polite">
        {methods.map((method) => {
          const row = study[method];
          const [fa, fr] = row.fixed;
          return (
            <section key={method}>
              <h4 className={style[method]}>{names[method]}</h4>
              <p>
                False accepts{" "}
                <strong>
                  {fa}/{row.impostor.toLocaleString("en-US")} · {pct(fa / row.impostor)}
                </strong>
              </p>
              <p>
                False rejects{" "}
                <strong>
                  {fr}/{row.genuine} · {pct(fr / row.genuine)}
                </strong>
              </p>
              <p>
                Equal error rate <strong>{pct(row.eer)}</strong>
              </p>
            </section>
          );
        })}
      </div>
      <p>
        Learned metric · 95% bootstrap interval for false rejects at {study.seconds} s is{" "}
        {study.metric.frrInterval.map(pct).join("–")}.
      </p>
    </div>
  );
}

function Rolling({ study }: { study: Study }) {
  const { subjects, stride } = archived;
  const checks = study.metric.timeline.length;
  const others = subjects * (subjects - 1);
  return (
    <section className={style.rolling}>
      <h4>Continuous scoring · {study.seconds} s window</h4>
      <p>
        {checks === 1
          ? "One full minute gives one check per person."
          : `Every ${stride} seconds the model checks the trailing ${study.seconds} seconds at the same cutoff. ${checks} checks per person.`}{" "}
        Bars show the share of owners accepted at each check. Repeated checks share participants
        {checks > 1 && study.seconds > stride ? " and overlap in time" : ""}.
      </p>
      {methods.map((method) => {
        const row = study[method];
        const rejects = row.timeline.reduce((total, [, fr]) => total + fr, 0);
        const accepts = row.timeline.reduce((total, [fa]) => total + fa, 0);
        return (
          <div key={method} className={style.trace}>
            <h4 className={style[method]}>{names[method]}</h4>
            <div className={style[method]}>
              <ol aria-label={`${names[method]} owner acceptance by window end`}>
                {row.timeline.map(([fa, fr], index) => {
                  const end = study.seconds + index * stride;
                  const label = `${end} s · ${subjects - fr}/${subjects} owners accepted · ${fa}/${others} others accepted`;
                  return (
                    <li key={end} title={label}>
                      <span className={style.sr}>{label}</span>
                      <i style={{ height: pct(1 - fr / subjects) }} />
                    </li>
                  );
                })}
              </ol>
              <div className={style.row}>
                <span>{study.seconds} s</span>
                {checks > 1 && <span>60 s</span>}
              </div>
            </div>
            <div>
              <p>
                False rejects{" "}
                <strong>
                  {rejects}/{subjects * checks} · {pct(rejects / (subjects * checks))}
                </strong>
              </p>
              <p>
                False accepts{" "}
                <strong>
                  {accepts}/{(others * checks).toLocaleString("en-US")} ·{" "}
                  {pct(accepts / (others * checks))}
                </strong>
              </p>
            </div>
          </div>
        );
      })}
    </section>
  );
}

export function ScoreCurves() {
  const [study, select] = useState(series.find((row) => row.seconds === 20) ?? series[0]);
  return (
    <GlassPanel className={style.panel} role="region" aria-label="PhysioNet score comparison">
      <div className={style.row}>
        <Heading
          eyebrow="PhysioNet · EEGMMIDB · Same visit"
          title="How often does a signal match?"
        />
        <div className={style.choice}>
          {series.map((row) => (
            <button
              type="button"
              key={row.seconds}
              aria-pressed={study.seconds === row.seconds}
              onClick={() => select(row)}
            >
              {row.seconds} s
            </button>
          ))}
        </div>
      </div>
      <p>
        Each method enrolled {archived.subjects} held-out participants with eyes open and checked
        them with eyes closed. Cutoffs targeted {archived.target * 100}% false accepts on{" "}
        {archived.calibration} separate people. These cap recordings measure signal matching.
        Cross-day wallet results use separate studies.
      </p>
      <div className={style.legend}>
        {methods.map((method) => (
          <span key={method} className={style[method]}>
            {names[method]}
          </span>
        ))}
      </div>
      <div className={style.columns}>
        <Curves study={study} />
        <Fixed study={study} />
      </div>
      <Rolling study={study} />
      <div className={style.links}>
        <a href="/evidence/SCORE_CURVES.md">Study method</a>
        <a href="/evidence/curves.json" download>
          Download chart data
        </a>
      </div>
    </GlassPanel>
  );
}
