"use client";
import type { VaultSnapshot } from "@noha/protocol";
import { useEffect, useState } from "react";
import { useApp } from "@/lib/app";
import { getReplayMetrics } from "@/lib/evidence";
import v2 from "../../../../ml/metrics/muse.json";
import portable from "../../../../ml/metrics/muse-portable.json";
import v31 from "../../../../ml/metrics/muse-v3.1.json";
import v3 from "../../../../ml/metrics/muse-v3.json";
import v41 from "../../../../ml/metrics/muse-v4.1.json";
import independent41 from "../../../../ml/metrics/muse-v4.1-independent.json";
import v42 from "../../../../ml/metrics/muse-v4.2.json";
import independent42 from "../../../../ml/metrics/muse-v4.2-independent.json";
import universe from "../../../../ml/metrics/muse-v4.2-universe.json";
import extended from "../../../../ml/metrics/muse-v4.2-universe-extended.json";
import interleaved from "../../../../ml/metrics/muse-v4.2-universe-interleaved.json";
import v4 from "../../../../ml/metrics/muse-v4.json";
import v5 from "../../../../ml/metrics/muse-v5.json";
import transfer from "../../../../ml/metrics/muse-v5-transfer.json";
import v6 from "../../../../ml/metrics/muse-v6.json";
import guarded from "../../../../ml/metrics/muse-v6-guard.json";
import individual from "../../../../ml/metrics/muse-v6-personal.json";
import v7 from "../../../../ml/metrics/muse-v7.json";
import repeat from "../../../../ml/metrics/muse-v7-repeat.json";
import { readingName } from "./CrossDay";
import { ScoreCurves } from "./ScoreCurves";
import { Button, GlassPanel, Heading, Icon } from "./ui";
import "@/styles/lab.css";

const publicModel = { name: "Weighted", prefix: "crossday_sealed_four_weighted" };
const studies = [
  [`${publicModel.name} model`, "Current public replay", publicModel.prefix],
  ["Extended model", "Earlier study", "crossday_sealed_four_extended"],
  ["Margin model", "Shorter enrollment", "crossday_sealed_four_margin"],
  ["Mixed spectral model", "Prior replay", "crossday_sealed_four_mixed"],
  ["Shape and phase", "Separate study", "crossday_sealed_four_phase"],
  ["Four sensors", "Held in memory", "crossday_memory_four_paired"],
  ["Full cap · 61 channels", "Held in memory", "crossday_memory_cap61_paired"],
  ["Four sensors, sealed", "Joint model", "crossday_sealed_four_joint"],
  ["Four sensors, sealed", "Paired model", "crossday_sealed_four_paired"],
];
const external = [
  ["Initial site transfer", "Unadjusted", "external_longterm_four_joint"],
  ["Reserved cohort", "Site-adjusted", "external_holdout_four_joint"],
];
type Report = Awaited<ReturnType<typeof getReplayMetrics>>;
function formatCount(count: (key: string) => number | undefined, key: string) {
  const fixed = count(key);
  if (fixed !== undefined) return fixed.toLocaleString("en-US");
  const low = count(`${key}_min`);
  const high = count(`${key}_max`);
  if (low !== undefined && high !== undefined)
    return `${low.toLocaleString("en-US")}–${high.toLocaleString("en-US")}`;
}

function Results() {
  const [results, set] = useState<Report>();
  const [site, toggle] = useState(false);
  const [attempt, retry] = useState(0);
  const { mode } = useApp();
  useEffect(() => {
    if (mode !== "replay") return;
    const controller = new AbortController();
    if (attempt) set(undefined);
    getReplayMetrics(controller.signal).then((report) => {
      if (!controller.signal.aborted) set(report);
    });
    return () => controller.abort();
  }, [mode, attempt]);
  const data = results?.status === "ready" ? results.data : null;
  const rows = site ? external : studies;
  const current = (key: string) => data?.[`${publicModel.prefix}_${key}`];
  const enrolled = current("enrolled");
  const participants = current("participants");
  const both = formatCount(current, "owners_both_final");
  const unusableOwner = formatCount(current, "same_unusable");
  const unusableOthers = formatCount(current, "other_unusable");
  return (
    <GlassPanel className="measures">
      <div className="spread">
        <Heading
          eyebrow={site ? "Evidence · OpenNeuro ds007176" : "Evidence · OpenNeuro ds004148"}
          title={site ? "Two return visits" : "A month later"}
        />
        {data && (
          <Button onClick={() => toggle(!site)}>{site ? "Month apart" : "Other site"}</Button>
        )}
      </div>
      {!data ? (
        <div className="lab-error">
          <Icon name="chart-2" size="lg" />
          <h3>
            {mode === "mock"
              ? "Not measured yet"
              : mode === "replay" && !results
                ? "Loading…"
                : "Measurements unavailable"}
          </h3>
          <p className="sub">
            {mode === "mock"
              ? "Run make demo to inspect the public recordings and return visits."
              : "Recorded measurements · separate from the current trial"}
          </p>
          {mode === "replay" && results && (
            <Button onClick={() => retry((n) => n + 1)}>Retry</Button>
          )}
        </div>
      ) : (
        <>
          <div className="study-scroll">
            <table>
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Owner passed</th>
                  <th>Others let in</th>
                  <th>Passed every time</th>
                </tr>
              </thead>
              <tbody>
                {rows.map(([label, detail, prefix]) => {
                  const count = (key: string) => data[`${prefix}_${key}`];
                  const fmt = (k: string) => formatCount(count, k) ?? "—";
                  const misses = count("participants") - count("enrolled");
                  // Draw the lower endpoint and keep the complete range in the adjacent text.
                  const owner = count("same_verified") ?? count("same_verified_min");
                  const every = count("owners_all") ?? count("owners_all_min");
                  const total = count("same_attempts"),
                    enrolled = count("enrolled");
                  return (
                    <tr key={prefix}>
                      <th>
                        {label}
                        <small>
                          {detail} · {fmt("readings")} readings
                        </small>
                        {site && (
                          <small>
                            {fmt("enrolled")}/{fmt("participants")} enrolled ·{" "}
                            {Number.isFinite(misses) ? misses : "—"} missed
                          </small>
                        )}
                      </th>
                      <td>
                        {Number.isFinite(owner) && total > 0 && (
                          <svg aria-hidden className="pass-ring" viewBox="0 0 28 28" fill="none">
                            <circle r="12" cx="14" cy="14" stroke="var(--color-chart-track)" />
                            <circle
                              r="12"
                              cx="14"
                              cy="14"
                              stroke="currentColor"
                              transform="rotate(-90,14,14)"
                              pathLength="100"
                              strokeDasharray={`${(owner * 100) / total} 100`}
                            />
                          </svg>
                        )}
                        {fmt("same_verified")}/{fmt("same_attempts")}
                      </td>
                      <td
                        className={
                          count("other_verified") || count("other_verified_max") ? "nonzero" : ""
                        }
                      >
                        {fmt("other_verified")}/{fmt("other_attempts")}
                      </td>
                      <td>
                        {Number.isFinite(every) && enrolled > 0 && enrolled <= 24 && (
                          <span
                            aria-hidden
                            className="pass-dots"
                            style={{ width: `${enrolled * 0.5}rem` }}
                          >
                            <i style={{ width: `${(100 * every) / enrolled}%` }} />
                          </span>
                        )}
                        {fmt("owners_all")}/{fmt("enrolled")}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!site && enrolled !== undefined && participants !== undefined && (
            <p className="mono-note">
              {publicModel.name} · {enrolled}/{participants} enrolled
              {both !== undefined && (
                <>
                  {" "}
                  · {both}/{enrolled} passed both final readings
                </>
              )}
              {unusableOwner !== undefined && unusableOthers !== undefined && (
                <>
                  {" "}
                  · Unusable attempts included ({unusableOwner} by owners, {unusableOthers} by
                  others)
                </>
              )}
            </p>
          )}
          <p className="mono-note">Ranges per run · same recordings · marks show lower bounds</p>
          {data.metric_20s_eer !== undefined && (
            <p className="mono-note">
              Separate within-visit test · 20 s held-out EER{" "}
              {(100 * data.metric_20s_eer).toFixed(2)}%
            </p>
          )}
        </>
      )}
    </GlassPanel>
  );
}
const costs = [
  ["ML-DSA-44", 1574740],
  ["Ed25519", 752576],
] as const;
const museStudies = { v2, v3, "v3.1": v31, v4, "v4.1": v41, "v4.2": v42, v5 };
type MuseTrials = typeof v4.controls.external_confirmation.full;

function runRange(values: number[]) {
  const low = Math.min(...values);
  const high = Math.max(...values);
  return low === high ? String(low) : `${low}–${high}`;
}

function TransferResults() {
  return (
    <section aria-label="Muse S transfer">
      <Heading eyebrow="UNIVERSE · Muse S" title="Lab and field recordings" />
      <p className="sub">
        We fitted v5 on each group’s first lab session, then tested two separate readings from a
        later date. Missing or short recordings count against completion.
      </p>
      {[
        { label: "Lab · 3–16 days later", study: transfer.lab },
        { label: "Field · 1–64 days later", study: transfer.field },
      ].map(({ label, study }) => (
        <div className="fact" key={label}>
          <span>{label}</span>
          <span>
            {study.same_returns_every_run.both_on_return_days} of {study.return_days} visits passed
            both checks in all {study.runs.length} runs
          </span>
          <span className="sub">
            {study.enrolled} of {study.people} enrolled. Wrong-person signatures per run ·{" "}
            {runRange(
              study.runs.map(({ readings: { A, B } }) => A.other_verified + B.other_verified),
            )}{" "}
            of{" "}
            {runRange(
              study.runs.map(({ readings: { A, B } }) => A.other_attempts + B.other_attempts),
            )}
            .
          </span>
        </div>
      ))}
      <a className="mono-note" href="/evidence/muse-v5-transfer.json" download>
        Download Muse S results
      </a>
    </section>
  );
}

function PortableMuseResults() {
  const { universe_wild, universe_lab } = portable.sites;
  return (
    <section aria-label="One-wearer research">
      <Heading eyebrow="UNIVERSE · Muse S" title="One-wearer research" />
      <p className="sub">
        This separate offline study uses only the wearer’s own EEG for enrollment. This model stays
        disabled. In the full groups of 22, a wrong-wearer reading signed in each study. The two
        groups share Lab 1 recordings. The rows below isolate the 11 wearers held out of
        development.
      </p>
      {[
        { label: "Held-out Wild", trial: universe_wild.held_out },
        { label: "Held-out Lab", trial: universe_lab.held_out },
      ].map(({ label, trial }) => (
        <div className="fact" key={label}>
          <span>{label}</span>
          <span>
            {trial.same_returns_every_run.both_on_return_days} of {trial.return_days} visits passed
            both checks in all {portable.protocol.runs} runs
          </span>
          <span className="sub">
            {trial.enrolled} of {trial.people} enrolled. {trial.eligible_return_days} usable return
            pairs. Another wearer matched{" "}
            {runRange(trial.runs.map(({ other }) => other.raw_matches))} of{" "}
            {runRange(trial.runs.map(({ other }) => other.usable_comparisons))} usable comparisons.
            Wrong-person signatures per run ·{" "}
            {runRange(trial.runs.map(({ other }) => other.verified))}.
          </span>
        </div>
      ))}
      <a className="mono-note" href="/evidence/muse-portable.json" download>
        Download one-wearer research
      </a>
    </section>
  );
}

function PersonalResults({ vault }: { vault: VaultSnapshot }) {
  const { go } = useApp();
  const transfer = v7.checks.heroic;
  return (
    <GlassPanel className="measures">
      <Heading eyebrow="UNIVERSE · Muse S · v7" title="One enrollment, two return dates" />
      <p>
        Lab 1 enrolls one wearer at a time. On a later date, reading A unlocks the vault and reading
        B signs. Each result counts wearers who completed both checks in all {v7.protocol.runs}{" "}
        runs.
      </p>
      <div className="facts">
        {(
          [
            ["Field", v7.field],
            ["Lab 2", v7.lab],
          ] as const
        ).map(([name, trial]) => (
          <div className="fact" key={name}>
            <span>{name}</span>
            <span>
              {trial.stable_people} of {trial.people} wearers
            </span>
            <span className="sub">
              {trial.eligible} had enough signal for both checks. {trial.wrong_matches} of{" "}
              {trial.wrong_usable} usable wrong-person readings matched. Outside the reference
              group, {trial.outside_panel_verified} of {trial.outside_panel_people} wearers
              completed both checks.
            </span>
          </div>
        ))}
        <div className="fact">
          <span>Both return dates</span>
          <span>
            {repeat.stable_people} of {repeat.people_with_two_visits} wearers
          </span>
          <span className="sub">
            {repeat.eligible} had enough signal on distinct dates. Participants{" "}
            {new Intl.ListFormat("en").format(repeat.verified_every_run.map(String))} signed with
            the same key after backup recovery.
          </span>
        </div>
      </div>
      <p className="sub">
        These recordings informed the model. On separate HEROIC enrollments,{" "}
        {transfer.replay_matches} of {transfer.wrong_usable} usable wrong-person readings passed the
        first check. V7 stays restricted to UNIVERSE replay.
      </p>
      <Button onClick={() => go(vault.account ? "security" : "onboarding")}>
        {vault.account ? "Review in Security" : "Open setup"}
      </Button>
      <a className="mono-note" href="/evidence/muse-v7.json" download>
        Download v7 measurements
      </a>
      <a className="mono-note" href="/evidence/muse-v7-repeat.json" download>
        Two-date study
      </a>
    </GlassPanel>
  );
}

function FieldResults({ vault }: { vault: VaultSnapshot }) {
  const { go } = useApp();
  return (
    <GlassPanel className="measures">
      <Heading eyebrow="UNIVERSE · Muse S · v6" title="From the lab to the field" />
      <p>
        Lab 1 supplied the enrollment and calibration recordings. On a later date, the first half of
        the clean EEG unlocked the vault. The second half signed a fresh challenge after a backup
        restore.
      </p>
      <div className="facts">
        {[
          { name: "Field", trial: v6.field, model: guarded.field },
          { name: "Lab", trial: v6.lab, model: guarded.lab },
        ].map(({ name, trial, model }) => {
          const wrong = runRange(
            model.runs.map(({ readings: { A, B } }) => A.other_verified + B.other_verified),
          );
          const { A, B } = model.runs[0].readings;
          return (
            <div className="fact" key={name}>
              <span>
                {name} · {trial.days.join("–")} days later
              </span>
              <span>
                {model.verified_pairs_every_run.length} of {trial.people} completed both steps in
                all {trial.runs.length} runs
              </span>
              <span className="sub">
                {trial.enrolled} enrolled. {trial.eligible} had enough clean EEG for both steps. The
                first v6 study reserved {trial.held_out} wearers, of whom {trial.held_out_verified}{" "}
                completed both. Wrong signatures per run · {wrong} of{" "}
                {A.other_attempts + B.other_attempts} attempts ({A.other_usable + B.other_usable}{" "}
                with usable EEG).
              </span>
            </div>
          );
        })}
        {vault.lastProof && (
          <div className="fact">
            <span>Last signature</span>
            <span>{readingName(vault, vault.lastProof.minute)}</span>
            <span className="sub">Verified locally</span>
          </div>
        )}
      </div>
      <p className="sub">
        The original model matched a missing wearer in each study. A stricter spectrum check
        rejected those matches and all tested recordings from HEROIC and Ahn. The same public
        recordings informed this change.
      </p>
      <p className="sub">
        One new enrollment at a time with fixed references ·{" "}
        {individual.field.verified_pairs_every_run.length} of {individual.field.people} field
        wearers and {individual.lab.verified_pairs_every_run.length} of {individual.lab.people} lab
        wearers completed both steps. This separate experiment stays outside the live headset.
      </p>
      <Button onClick={() => go(vault.account ? "security" : "onboarding")}>
        {vault.account ? "Review in Security" : "Open setup"}
      </Button>
      <a className="mono-note" href="/evidence/muse-v6-guard.json" download>
        Download v6 measurements
      </a>
      <a className="mono-note" href="/evidence/muse-v6.json" download>
        Original study
      </a>
      <a className="mono-note" href="/evidence/muse-v6-personal.json" download>
        One-at-a-time study
      </a>
    </GlassPanel>
  );
}

function MuseRecordings({ vault }: { vault: VaultSnapshot }) {
  const { go } = useApp();
  const profile = vault.museProfile;
  if (profile === "v7") return <PersonalResults vault={vault} />;
  if (profile === "v6") return <FieldResults vault={vault} />;
  if (!profile || !Object.hasOwn(museStudies, profile))
    return (
      <GlassPanel className="measures">
        <Heading eyebrow="HEROIC · Muse 2" title="Public EEG replay" />
        <p>Measurements for this profile are unavailable.</p>
      </GlassPanel>
    );
  const report = museStudies[profile as keyof typeof museStudies];
  const independent =
    profile === "v4.2" ? independent42 : profile === "v4.1" ? independent41 : null;
  const cohort =
    profile === "v5" || profile === "v4.2" || profile === "v4.1" ? museStudies[profile] : null;
  const controls = "controls" in report ? report.controls : null;
  const external = controls?.external_confirmation.full;
  const clips = Object.values<Record<string, MuseTrials>>(controls ?? {}).flatMap((group) =>
    Object.entries(group).flatMap(([width, counts]) => (width === "full" ? [] : [counts])),
  );
  const runs = report.runs.map((run) =>
    Object.values(run.visits).flatMap((visit) => Object.values(visit.readings)),
  );
  function count(key: keyof (typeof runs)[number][number]) {
    const perRun = runs.map((readings) => readings.reduce((sum, row) => sum + row[key], 0));
    return runRange(perRun);
  }
  const { both_on_return_days: both, people_at_least_once: people } = report.same_returns_every_run;
  return (
    <GlassPanel className="measures">
      <Heading eyebrow={`HEROIC · Muse 2 · ${profile}`} title="Public EEG replay" />
      <p>
        {profile === "v4" || cohort
          ? `Calibration and enrollment used only Visit 2 from these ${report.enrolled} wearers.`
          : `The model learned from visits 2 and 3 of these ${report.enrolled} wearers.`}{" "}
        Separate sets of four-second EEG intervals supply the unlock and payment checks.
        {profile === "v5" && " This development study includes previously reviewed return visits."}
      </p>
      <div>
        <div className="fact">
          <span>Enrollment</span>
          <span>Visit 2 · A and B</span>
          <span className="sub">
            {vault.owner ? `Participant ${vault.owner}` : "First home visit"}
          </span>
        </div>
        <div className="fact">
          <span>Visits 4 and 5</span>
          <span>
            Both checks passed on {both} of {report.return_days} visits
          </span>
          <span className="sub">
            {people} of {report.enrolled} wearers passed both checks on at least one date in all{" "}
            {report.protocol.runs} runs.
          </span>
        </div>
        <div className="fact">
          <span>Per run</span>
          <span>
            {count("owner_verified")} of {count("owner_attempts")} owner attempts verified
          </span>
          <span className="sub">
            {count("other_verified")} of {count("other_attempts")} other-person attempts verified
          </span>
        </div>
        {external && (
          <div className="fact">
            <span>Ahn · Muse 2</span>
            <span>{external.readings} control recordings</span>
            <span className="sub">
              {external.reached} reached key recovery · {runRange(external.other_verified)} of{" "}
              {external.other_attempts} other-person attempts verified per run
            </span>
          </div>
        )}
        {clips.length > 0 && (
          <div className="fact">
            <span>Shorter clips</span>
            <span>HEROIC and Ahn</span>
            <span className="sub">
              {runRange(
                report.runs.map((_, i) =>
                  clips.reduce((sum, row) => sum + row.other_verified[i], 0),
                ),
              )}{" "}
              of {clips.reduce((sum, row) => sum + row.other_attempts, 0).toLocaleString("en-US")}{" "}
              other-person attempts verified per run on shorter and shifted clips.
            </span>
          </div>
        )}
        {cohort && (
          <div className="fact">
            <span>Two return dates</span>
            <span>
              {cohort.same_returns_every_run.people_both_days} of{" "}
              {cohort.runs[0].visits["5"].readings.A.owner_attempts} wearers
            </span>
            <span className="sub">
              Unlocked and signed on both dates in all {cohort.protocol.runs} runs.
            </span>
          </div>
        )}
        {independent && (
          <div className="fact">
            <span>Other cohorts</span>
            <span>Both checks · all five runs</span>
            <span className="sub">
              Lab caps · {independent.sites.ds004148.both_every_run} of{" "}
              {independent.sites.ds004148.people} one month later,{" "}
              {independent.sites.ds005385.both_every_run} of {independent.sites.ds005385.people}{" "}
              after 5–6 years. Ahn Muse 2 · {independent.sites.ahn_same_day.both_every_run} of{" "}
              {independent.sites.ahn_same_day.people} on the same day.
            </span>
          </div>
        )}
        {profile === "v4.2" && (
          <>
            <div className="fact">
              <span>Independent Muse S</span>
              <span>UNIVERSE · 3–16 days apart</span>
              <span className="sub">
                Each test used Lab 1 to fit and enroll. Lab 2 supplied separate unlock and signing
                readings. The exploratory alternating test takes A and B from the same time period.
              </span>
            </div>
            {[
              { trial: universe, label: "Fixed eight minutes" },
              { trial: extended, label: "Longer recording" },
              { trial: interleaved, label: "Alternating intervals" },
            ].map(({ trial, label }) => {
              const attempts = trial.runs.map(
                ({ readings }) => readings.A.other_attempts + readings.B.other_attempts,
              );
              const verified = trial.runs.map(
                ({ readings }) => readings.A.other_verified + readings.B.other_verified,
              );
              return (
                <div className="fact" key={trial.acquisition.split}>
                  <span>{label}</span>
                  <span>
                    {trial.same_returns_every_run.people_at_least_once} of {trial.people} passed
                    both checks
                  </span>
                  <span className="sub">
                    {trial.enrolled} enrolled. {runRange(verified)} of {runRange(attempts)}{" "}
                    other-person attempts verified per run.
                  </span>
                </div>
              );
            })}
          </>
        )}
        {profile === "v3" && (
          <p className="sub">
            A separate v3 stress test verified five wrong-person signatures on shorter external
            clips. Public replay uses full recordings.
          </p>
        )}
        {vault.account && (
          <div className="fact">
            <span>Return</span>
            <span>Available recordings</span>
            <span className="sub">
              {vault.minutes.map((n) => readingName(vault, n)).join(", ")}
            </span>
          </div>
        )}
        {vault.lastProof && (
          <div className="fact">
            <span>Last signature</span>
            <span>{readingName(vault, vault.lastProof.minute)}</span>
            <span className="sub">Verified locally</span>
          </div>
        )}
      </div>
      <Button onClick={() => go(vault.account ? "security" : "onboarding")}>
        {vault.account ? "Review in Security" : "Open setup"}
      </Button>
      <a className="mono-note" href={`/evidence/muse-${profile}.json`} download>
        Download {profile} measurements
      </a>
      {profile === "v5" && (
        <>
          <TransferResults />
          <PortableMuseResults />
        </>
      )}
      {independent && (
        <a className="mono-note" href={`/evidence/muse-${profile}-independent.json`} download>
          Download independent results
        </a>
      )}
      {profile === "v4.2" && (
        <>
          <a className="mono-note" href="/evidence/muse-v4.2-universe.json" download>
            Download Muse S fixed-window results
          </a>
          <a className="mono-note" href="/evidence/muse-v4.2-universe-extended.json" download>
            Download Muse S longer-window results
          </a>
          <a className="mono-note" href="/evidence/muse-v4.2-universe-interleaved.json" download>
            Download Muse S alternating results
          </a>
        </>
      )}
    </GlassPanel>
  );
}

export function Transparency() {
  const { mode, vault } = useApp();
  const facts = vault?.muse
    ? [
        vault.museProfile === "v6" || vault.museProfile === "v7"
          ? ["Signal", "UNIVERSE", "Public Muse S EEG"]
          : ["Signal", "HEROIC", "Public Muse 2 EEG"],
        ["Channels", "Four", "AF7 / AF8 / TP9 / TP10"],
        ["Signature", "Local", "ML-DSA-44"],
        ["Unlock", "90 seconds", "A separate recording signs each payment"],
        vault.testnet
          ? ["Wallet", "Stellar testnet", "Separate from the local simulated balance"]
          : ["Wallet", "Simulated XLM", "Local instructions only"],
        vault.testnet
          ? ["Attack Lab", "Stellar testnet", "Disposable transfers and separate archived controls"]
          : ["Attack Lab", "Local checks", "Fresh runs and archived controls"],
        ["Quantum break", "Simulated", "Fee-payer compromise assumed"],
      ]
    : [
        [
          "Signal",
          mode === "mock" ? "Synthetic" : vault?.local ? "Imported" : "Public replay",
          mode === "mock"
            ? "Four generated channels"
            : vault?.local
              ? "Two local visits"
              : vault?.account
                ? "OpenNeuro · Four positions"
                : "PhysioNet · T9/T10 proxies",
        ],
        [
          "Blink",
          vault?.local ? "Off" : "Simulated",
          vault?.local ? "Local files only" : "Local cue response",
        ],
        mode === "mock"
          ? ["Signature", "Simulated", "Local wallet"]
          : ["Signature", "Verified", "make auth · ML-DSA-44"],
        ["Heartbeat", mode === "mock" ? "Simulated" : "Testnet", "90-second contract window"],
        [
          "Attack Lab",
          vault?.testnet ? "Stellar testnet" : "Local checks",
          mode === "mock" ? "Fixed test fixtures" : "Fresh runs and archived testnet receipts",
        ],
        ["Quantum break", "Simulated", "Fee-payer compromise assumed"],
        ["Passkeys", vault?.passkey ? "Registered" : "Optional", "Local WebAuthn above 100 XLM"],
      ];
  return (
    <div className="transparency">
      <div data-focus="evidence" className="evidence-pair">
        {vault?.muse ? <MuseRecordings vault={vault} /> : <Results />}
        <GlassPanel className="costs">
          <Heading eyebrow="Cost" title="Signature verification" />
          <h3>
            <strong>{(costs[0][1] / costs[1][1]).toFixed(1)}× </strong>the cost of Ed25519
          </h3>
          {costs.map(([label, value]) => (
            <div key={label}>
              <div className="spread">
                {label}
                <span className="mono-note">{value.toLocaleString("en-US")}</span>
              </div>
              <div className="meter">
                <i style={{ width: `${(100 * value) / costs[0][1]}%` }} />
              </div>
            </div>
          ))}
          <p className="sub">CPU instructions per signature · local host</p>
          <div className="spread">
            Signature <span className="mono-note">2,420 B vs 64 B</span>
          </div>
          <div className="spread">
            Public key <span className="mono-note">1,312 B vs 32 B</span>
          </div>
        </GlassPanel>
      </div>
      {mode === "replay" && <ScoreCurves />}
      <div className="evidence-pair">
        <GlassPanel>
          <Heading eyebrow="Provenance" title="What’s real" />
          {facts.map(([name, kind, text]) => (
            <div key={name} className="fact">
              <span>{name}</span>
              <span className="flex-line">
                <Icon name="info-circle" size="sm" />
                {kind}
              </span>
              <span className="sub">{text}</span>
            </div>
          ))}
        </GlassPanel>
        <GlassPanel className="limits">
          <Heading eyebrow="Limits" title="What the tests measure" />
          {[
            "Some owners fail to verify on return visits.",
            vault?.muse
              ? "Public recordings can be replayed by anyone."
              : "A headset stream can have an unverified source.",
            "Leaked helper data can aid offline guessing.",
            vault?.muse
              ? "A verified signature confirms the signing key. It cannot establish who started the replay."
              : "The fee payer still signs with Ed25519.",
            "Zero observed false accepts in a study cannot rule out future errors.",
          ].map((x) => (
            <p key={x}>
              <Icon name="info-circle" size="sm" />
              {x}
            </p>
          ))}
          <p>
            <a href="/evidence/metrics.md">Metrics</a> ·{" "}
            <a href="/evidence/TRANSACTIONS.md">Transaction journal</a>
          </p>
          <p className="mono-note">
            <a href="https://www.figma.com/community/file/1166831539721848736">
              Solar icons by 480 Design
            </a>
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
          </p>
        </GlassPanel>
      </div>
    </div>
  );
}
