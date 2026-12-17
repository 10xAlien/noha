"use client";
import type { Attack } from "@noha/protocol";
import { useCallback, useEffect, useRef, useState } from "react";
import { shorten, useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { getReplayMetrics, subscribeReplayControls } from "@/lib/evidence";
import { vaultApi } from "@/lib/vault";
import { GuardedChecks } from "./GuardedChecks";
import { Button, Chip, GlassPanel, Heading, Icon } from "./ui";
import "@/styles/lab.css";

type Case = Attack["scenario"];
const gates = ["Sensor", "Identity", "Liveness", "Key", "Account"];
const icons = ["headphones-round", "face-scan-circle", "eye", "key-minimalistic", "wallet"];
const scenarios: Record<Case, [string, string, number]> = {
  impostor: ["Impostor", "Compare two synthetic noise profiles with the calibrated matcher.", 1],
  replay: [
    "Replayed EEG",
    "Repeat one timestamp and check whether the presence machine counts a fresh match.",
    2,
  ],
  synthetic: ["Synthetic EEG", "Give the blink detector four flat channels.", 2],
  edited: [
    "Edited signal",
    "Check a discontinuity in a synthetic channel against the quality filter.",
    0,
  ],
  stolen_device: ["Locked device", "Ask a locked session for a heartbeat.", 3],
  helper_leak: [
    "Helper integrity",
    "Check whether a modified dummy record passes AES-GCM authentication.",
    3,
  ],
  forged_signature: [
    "Forged signature",
    "Verify the public ML-DSA-44 fixture, then check a changed signature.",
    4,
  ],
  signature_replay: [
    "Signature replay",
    "Check the original signature against a different request digest.",
    4,
  ],
  stale_heartbeat: ["Stale heartbeat", "Compare the mock spending window at 90 and 91 seconds.", 4],
  fee_payer: [
    "Quantum break",
    "Simulate a compromised fee payer. Compare its identifier with the wallet signer.",
    4,
  ],
};
const cases = Object.keys(scenarios) as Case[];
const archive: Case[] = ["impostor", "replay", "forged_signature", "stale_heartbeat"];
type Result = { steps: readonly Attack[]; status: Attack["status"] };
function CrossDayResult() {
  const [counts, show] = useState<readonly number[]>();
  useEffect(() => {
    const abort = new AbortController();
    getReplayMetrics(abort.signal).then((report) => {
      if (abort.signal.aborted || report.status !== "ready") return;
      const values = ["cap61", "four"].flatMap((which) =>
        ["verified", "attempts"].map(
          (field) => report.data[`crossday_memory_${which}_paired_other_${field}`],
        ),
      );
      if (values.every(Number.isSafeInteger) && values[1] > 0 && values[3] > 0) show(values);
    });
    return () => abort.abort();
  }, []);
  if (!counts) return null;
  return (
    <div className="outcome tone-locked">
      <h2>
        <Icon name="danger-triangle" />
        Other-person verification · month-apart study
      </h2>
      <p>
        Separate study · {counts[0]}/{counts[1]} passed with the 61-channel lab cap. The
        four-position setup accepted {counts[2]}/{counts[3]}. No payment was submitted.
      </p>
    </div>
  );
}
type Path = "local" | "testnet" | "archive";
const networkDescription: Partial<Record<Case, string>> = {
  forged_signature: "Submit a transfer with an invalid ML-DSA signature.",
  signature_replay: "Use a signed authorization again to test replay protection.",
  stale_heartbeat: "Let the 90-second heartbeat window expire, then submit a signed payment.",
  fee_payer: "Assume a compromised fee payer and try to spend without the wallet signature.",
};

function TestnetReceipt({ hash }: { hash: string }) {
  return (
    <a
      href={`https://stellar.expert/explorer/testnet/tx/${hash}`}
      className="lab-receipt"
      target="_blank"
      rel="noreferrer"
    >
      <span className="flex-line">
        View on Stellar Expert <Icon name="arrow-right-up" size="sm" />
      </span>
      <code>{hash}</code>
    </a>
  );
}

function TestnetResult({ scenario }: { scenario: Case }) {
  const { lab } = useApp();
  const [latest, ...earlier] = lab.attempts.filter((item) => item.scenario === scenario);
  const running = lab.pending === scenario;
  return (
    <div aria-live="polite">
      {running ? (
        <div role="status" className="lab-pending">
          <Icon name="stopwatch" />
          {scenario === "stale_heartbeat"
            ? "Waiting for the heartbeat window to expire and the next ledger to close. Allow about two minutes."
            : "Checking the test account and waiting for Stellar testnet to confirm the transfer attempt…"}
        </div>
      ) : latest ? (
        <div className={`outcome tone-${latest.status === "blocked" ? "present" : "locked"}`}>
          <h2>
            <Icon name={latest.status === "blocked" ? "shield-check" : "danger-triangle"} />
            {latest.status === "blocked"
              ? "Blocked on chain"
              : latest.status === "accepted"
                ? "Transfer accepted"
                : "Check unavailable"}
          </h2>
          <p>{latest.detail}</p>
          {latest.hash && <TestnetReceipt hash={latest.hash} />}
        </div>
      ) : (
        <p>Each run submits a public attempt. Even a rejected transaction has a hash.</p>
      )}
      {((running && latest) || earlier.length > 0) && (
        <details className="lab-receipts">
          <summary>Earlier attempts</summary>
          {(running ? [latest, ...earlier] : earlier).map((row) => (
            <div key={row.runId}>
              <p>{row.detail}</p>
              {row.hash && <TestnetReceipt hash={row.hash} />}
            </div>
          ))}
        </details>
      )}
    </div>
  );
}

export function AttackLab() {
  const { mode, recent, tour, vault, lab } = useApp();
  const online = mode === "replay" && !!vault?.testnet && !tour;
  const [path, choose] = useState<Path>();
  const selected =
    mode !== "replay" ? "local" : tour ? "archive" : (path ?? (online ? "testnet" : "archive"));
  const network = selected === "testnet" && online;
  const fixed = mode === "replay" && selected === "local";
  const replay = selected === "archive";
  const list = replay ? archive : cases;
  const runBox = useRef<HTMLDivElement>(null);
  const [which, pick] = useState<Case>(tour ? "replay" : (lab.pending ?? "replay"));
  const [history, save] = useState<Partial<Record<Case, Result>>>({});
  const [key, waitFor] = useState("");
  const [checking, start] = useState(false);
  const pending = network ? !!lab.pending : checking;
  const [attempt, request] = useState(0);
  const [evidence, read] = useState<readonly Attack[] | null>();
  const [title, description, gate] = scenarios[which];
  const index = list.indexOf(which);
  const resultFor = (id: Case): Result | undefined => {
    if (!network) return history[id];
    const last = lab.attempts.find((item) => item.scenario === id);
    if (last) return { status: last.status, steps: [last] };
  };
  const current = resultFor(which);
  function change(path: Path) {
    save({});
    pick("replay");
    read(undefined);
    choose(path);
  }
  const error = current?.status === "error";
  useEffect(() => {
    if (!replay) return;
    if (attempt) read(undefined);
    return subscribeReplayControls((r) => read(r.status === "ready" ? r.data : null));
  }, [replay, attempt]);
  const record = useCallback((scenario: Case, result: Result) => {
    save((all) => ({ ...all, [scenario]: result }));
    start(false);
    waitFor("");
  }, []);
  useEffect(() => {
    if (!key) return;
    const steps = recent
      .flatMap((e) =>
        e.type === "attack.step" && e.data.runId === key && e.data.scenario === which
          ? [e.data]
          : [],
      )
      .reverse();
    const done = steps.find((s) => s.step === "finish");
    if (done) {
      const tid = setTimeout(() => record(which, { steps, status: done.status }), 700);
      return () => clearTimeout(tid);
    }
  }, [key, recent, which, record]);
  useEffect(() => {
    if (!key) return;
    const timeout = setTimeout(() => record(which, { steps: [], status: "error" }), 6000);
    return () => clearTimeout(timeout);
  }, [key, which, record]);
  async function run() {
    if (pending) return;
    if (network) return lab.run(which);
    if (replay) {
      const steps = evidence?.filter((row) => row.scenario === which);
      if (!steps?.length) {
        request((n) => n + 1);
        return;
      }
      record(which, {
        steps,
        status: steps.some((row) => row.status === "blocked") ? "blocked" : "error",
      });
      return;
    }
    if (fixed) {
      start(true);
      try {
        const result = await vaultApi.control(which);
        if (result.scenario !== which || result.step !== "finish" || result.status === "running")
          throw Error();
        record(which, { steps: [result], status: result.status });
      } catch {
        record(which, { steps: [], status: "error" });
      }
      return;
    }
    if (mode !== "mock") return;
    start(true);
    try {
      waitFor((await mock.attack(which)).runId);
    } catch {
      record(which, { steps: [], status: "error" });
    }
  }
  useEffect(() => {
    if (!tour || which !== "replay") return;
    let active = true;
    if (mode === "mock") {
      const id = setTimeout(() => {
        start(true);
        mock
          .attack("replay")
          .then((r) => {
            if (active) waitFor(r.runId);
          })
          .catch(() => {
            if (active) record("replay", { status: "error", steps: [] });
          });
      }, 0);
      return () => {
        active = false;
        clearTimeout(id);
      };
    }
    const rows = evidence?.filter((row) => row.scenario === "replay");
    if (rows?.some((row) => row.status === "blocked"))
      record("replay", { status: "blocked", steps: rows });
  }, [tour, mode, which, record, evidence]);
  const groups = replay
    ? ["Recorded signal", "Wallet receipts"]
    : ["Your mind", "Your key", "The chain"];
  const group = (n: number) => (replay ? Number(n >= 2) : n < 4 ? 0 : n < 6 ? 1 : 2);
  const onChain = replay && current?.steps.find((s) => s.hash && s.status === "blocked");
  return (
    <div className="lab-grid">
      {!tour && <GuardedChecks />}
      <GlassPanel className="case-list">
        <Heading
          eyebrow="Scenarios"
          title={
            list.length + (replay ? " archived controls" : network ? " testnet checks" : " checks")
          }
        />
        {mode === "replay" && !tour && (
          <Button
            disabled={pending}
            onClick={() => change(replay ? (online ? "testnet" : "local") : "archive")}
          >
            {replay ? (online ? "Run on testnet" : "Run fresh checks") : "View archive"}
          </Button>
        )}
        {groups.map((label, i) => (
          <section key={label}>
            <p className="mono-note">{label}</p>
            {list
              .filter((_, n) => group(n) === i)
              .map((id) => {
                const [name, , stage] = scenarios[id],
                  status = resultFor(id)?.status;
                return (
                  <button
                    key={id}
                    type="button"
                    data-scenario={id}
                    aria-pressed={id === which}
                    className="flex-line"
                    disabled={pending}
                    onClick={() => {
                      pick(id);
                      runBox.current?.scrollIntoView({ block: "nearest" });
                    }}
                  >
                    <Icon name={icons[stage]} size="sm" />
                    {name}
                    <span>
                      {pending && which === id
                        ? "Running"
                        : status === "blocked"
                          ? "Blocked"
                          : status === "accepted"
                            ? "Accepted"
                            : status === "error"
                              ? "Failed"
                              : replay
                                ? "Archive"
                                : "Not run"}
                    </span>
                  </button>
                );
              })}
          </section>
        ))}
      </GlassPanel>
      <GlassPanel className="run-box" data-focus="lab">
        <div className="spread" ref={runBox}>
          <div>
            <p className="sub">
              {groups[group(index)]} · {index + 1} of {list.length}
            </p>
            <h1>{title}</h1>
          </div>
          <div className="flex-line">
            {current && !pending && !error && (
              <Button icon="restart" onClick={run}>
                {replay ? "Review" : "Run again"}
              </Button>
            )}
            <Button
              variant="primary"
              icon={pending ? "stopwatch" : "play"}
              disabled={pending || mode === "live" || (replay && evidence === undefined)}
              onClick={
                current && !pending && !error ? () => pick(list[(index + 1) % list.length]) : run
              }
            >
              {pending
                ? "Running"
                : error || (replay && evidence === null)
                  ? "Try again"
                  : current
                    ? "Next attack"
                    : replay
                      ? "Read evidence"
                      : "Run attack"}
            </Button>
          </div>
        </div>
        <p>
          {replay
            ? "Archived checks · positive controls are legitimate attempts."
            : network
              ? (networkDescription[which] ?? description)
              : description}
          {fixed && " Synthetic fixture · isolated from your vault."}
        </p>
        {network && (
          <div className="lab-network">
            <Chip icon="global" tone="info">
              Stellar testnet
            </Chip>
            <span>0.01 test XLM · Disposable account → its fee payer</span>
            {gate < 4 && (
              <p>
                After the local check, the lab submits the transfer without the required proof. The
                contract sees only the transaction.
              </p>
            )}
          </div>
        )}
        {which === "fee_payer" && <Chip icon="test-tube">Simulated fee-payer compromise</Chip>}
        <div className="defenses">
          {gates.map((item, i) => (
            <div
              key={item}
              className={i === gate && (pending || (current && !error)) ? "active" : ""}
            >
              <span className="orb">
                <Icon name={icons[i]} />
              </span>
              {item}
            </div>
          ))}
        </div>
        {network ? (
          <TestnetResult scenario={which} />
        ) : (
          <div aria-live="polite">
            {error || (replay && evidence === null) ? (
              <div className="lab-error">
                <Icon name="danger-triangle" size="lg" />
                <h2>Check unavailable</h2>
                <p>Reconnect to the engine and try again. No result recorded.</p>
              </div>
            ) : (
              <>
                <p className="sub">Steps</p>
                {pending ? (
                  <p>Running a fixed local check…</p>
                ) : current ? (
                  <>
                    {current.steps.map((row) => (
                      <div className="lab-step" key={row.step}>
                        <Icon
                          name={row.status === "blocked" ? "shield-check" : "check-circle"}
                          size="sm"
                        />
                        <span>{row.detail}</span>
                        {row.hash ? (
                          <a
                            title={row.hash}
                            target="_blank"
                            rel="noreferrer"
                            href={`https://stellar.expert/explorer/testnet/tx/${row.hash}`}
                          >
                            {shorten(row.hash)}
                          </a>
                        ) : (
                          <span className="mono-note">
                            {row.status === "accepted" && replay
                              ? "Positive control"
                              : replay
                                ? "Archived"
                                : "Local"}
                          </span>
                        )}
                      </div>
                    ))}
                    <div
                      className={`outcome ${current.status === "accepted" ? "tone-locked" : ""}`}
                    >
                      <h2>
                        <Icon
                          name={current.status === "accepted" ? "danger-triangle" : "shield-check"}
                        />{" "}
                        {current.status === "accepted"
                          ? "Unexpected acceptance"
                          : onChain
                            ? "Blocked on chain · archived"
                            : replay
                              ? "Blocked · archived control"
                              : "Blocked by the local check"}
                      </h2>
                      <p>
                        {replay
                          ? "Run make controls to recheck the archived decisions."
                          : "Isolated fixture · wallet unchanged"}
                      </p>
                    </div>
                    {replay && which === "impostor" && <CrossDayResult />}
                  </>
                ) : (
                  <p>
                    {tour
                      ? "Choose a check after the tour to inspect its outcome."
                      : replay
                        ? "Read the archived result for this scenario."
                        : "Run a check to see each step."}
                  </p>
                )}
              </>
            )}
          </div>
        )}
      </GlassPanel>
    </div>
  );
}
