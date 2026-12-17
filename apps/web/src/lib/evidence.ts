"use client";

import type { Attack, Metrics } from "@noha/protocol";
import { engineOrigin as origin, pairing } from "./loopback";

export type Evidence<T> = { status: "ready"; data: T } | { status: "missing" | "unavailable" };

type Controls = Evidence<readonly Readonly<Attack>[]>;
type Measurements = Evidence<Readonly<Metrics["measurements"]>>;
type Fields = Record<string, unknown>;

const timeout = 5000;
const absent = "Archived controls unavailable";
const archived =
  "Archived controls • includes historical testnet receipts • positive_ steps are legitimate";

function object(value: unknown): value is Fields {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function exact(value: unknown, fields: string[]): value is Fields {
  return (
    object(value) &&
    Object.keys(value).length === fields.length &&
    fields.every((key) => Object.hasOwn(value, key))
  );
}

function unit(value: unknown): value is number {
  return typeof value === "number" && value >= 0 && value <= 1;
}

function quality(data: unknown) {
  return (
    exact(data, ["overall", "perChannel"]) &&
    unit(data.overall) &&
    exact(data.perChannel, ["AF7", "AF8", "TP9", "TP10"]) &&
    Object.values(data.perChannel).every(unit)
  );
}

const columns = ["runId", "scenario", "step", "status", "detail", "hash"];
// Same complete-file pin as services/attacks. Normalize only object field order and whitespace.
const reportDigest = "550ae5aae06d109c2f7701d8b00038183892dd480e3c0088bc676f49aede411d";

async function validateControls(rows: Fields[]): Promise<Controls> {
  const bytes = new TextEncoder().encode(`${JSON.stringify(rows, columns, 2)}\n`);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const digest = Array.from(hash, (n) => n.toString(16).padStart(2, "0")).join("");
  if (digest !== reportDigest) return { status: "unavailable" };
  // The exact pin fixes all ten protocol rows including their order, prose and transaction hashes.
  return {
    status: "ready",
    data: Object.freeze(rows.map((row) => Object.freeze(row))) as readonly Readonly<Attack>[],
  };
}

/** Read one archived replay prelude. No messages are sent and no partial rows are published. */
export function subscribeReplayControls(onResult: (result: Controls) => void): () => void {
  let socket: WebSocket;
  try {
    socket = new WebSocket(`${origin.replace("http:", "ws:")}/ws?evidence=1`);
    const key = typeof sessionStorage === "undefined" ? null : pairing();
    if (key) socket.onopen = () => socket.send(key);
  } catch {
    onResult({ status: "unavailable" });
    return () => {};
  }
  const rows: Fields[] = [];
  let expected: 0 | 10 | undefined;
  let done = false;
  const timer = setTimeout(fail, timeout);
  function disconnect() {
    if (!socket.onmessage) return;
    socket.onmessage = socket.onerror = socket.onclose = null;
    socket.close();
  }
  function dispose() {
    done = true;
    clearTimeout(timer);
    disconnect();
  }
  function finish(result: Controls) {
    if (done) return;
    dispose();
    onResult(result);
  }
  function fail() {
    finish({ status: "unavailable" });
  }

  socket.onerror = socket.onclose = fail;
  socket.onmessage = ({ data: raw }) => {
    if (done) return;
    if (typeof raw !== "string" || raw.length > 4096) return fail();
    let event: unknown;
    try {
      event = JSON.parse(raw);
    } catch {
      return fail();
    }
    if (
      !exact(event, ["type", "mode", "ts", "data"]) ||
      event.mode !== "replay" ||
      typeof event.ts !== "number" ||
      !Number.isSafeInteger(event.ts) ||
      event.ts < 0
    )
      return fail();
    const data = event.data;
    if (expected === undefined) {
      if (
        event.type !== "system.mode" ||
        !exact(data, ["mode", "labels"]) ||
        data.mode !== "replay" ||
        !Array.isArray(data.labels) ||
        !data.labels.every((label) => typeof label === "string")
      )
        return fail();
      const markers = data.labels.filter((label) => label === archived || label === absent);
      if (markers.length !== 1) return fail();
      expected = markers[0] === archived ? 10 : 0;
      return;
    }
    if (rows.length < expected) {
      if (event.type !== "attack.step" || !exact(data, columns)) return fail();
      rows.push(data);
      return;
    }
    // The normal replay starts with quality. This delimiter rules out partial and oversized feeds.
    if (event.type !== "eeg.quality" || !quality(data)) return fail();
    if (expected === 0) return finish({ status: "missing" });
    disconnect();
    void validateControls(rows).then(finish, fail);
  };
  return dispose;
}

const rates =
  /^(?:baseline_(?:4|12)s|(?:metric|reference)_(?:4|12|20|60)s)_(?:eer|far|frr)(?:_low|_high)?$/;
const trials =
  /^(?:baseline_(?:4|12)s|(?:metric|reference)_(?:4|12|20|60)s)_(?:genuine|impostor)_trials$/;
const comparison = ["same_attempts", "same_verified", "other_attempts", "other_verified"];
const shared = ["participants", "runs", "enrolled", "readings", "owners_all", ...comparison];
const memory = [...shared, "owners_at_least_two"];
const sealed = [
  ...shared,
  "owners_both_final",
  "same_unusable",
  "other_unusable",
  ...comparison.map((key) => `final_${key}`),
];
const external = [
  ...shared,
  "same_opportunities",
  ...comparison.flatMap((key) => [`visit3_${key}`, `visit4_${key}`]),
];
const history = new Set(
  Object.entries({
    crossday_memory_four_paired: memory,
    crossday_memory_cap61_paired: memory,
    crossday_sealed_four_paired: sealed,
    crossday_sealed_four_joint: sealed,
    crossday_sealed_four_weighted: sealed,
    crossday_sealed_four_extended: sealed,
    crossday_sealed_four_margin: sealed,
    crossday_sealed_four_mixed: sealed,
    crossday_sealed_four_phase: sealed,
    external_holdout_four_joint: external,
    external_longterm_four_joint: external,
  }).flatMap(([prefix, fields]) => fields.map((field) => `${prefix}_${field}`)),
);

function measurement(key: string, value: unknown): value is number {
  if (rates.test(key)) return unit(value);
  return (
    (trials.test(key) || history.has(key.replace(/_(?:min|max)$/, ""))) &&
    typeof value === "number" &&
    Number.isSafeInteger(value) &&
    value >= 0
  );
}

/** Get historical aggregates only. A valid replay response with no reports is distinct from an error. */
export async function getReplayMetrics(signal?: AbortSignal): Promise<Measurements> {
  try {
    const deadline = AbortSignal.timeout(timeout);
    const response = await fetch(`${origin}/metrics`, {
      method: "GET",
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
      signal: signal ? AbortSignal.any([signal, deadline]) : deadline,
    });
    if (!response.ok) return { status: "unavailable" };
    const raw = await response.text();
    if (raw.length > 65536) return { status: "unavailable" };
    const value: unknown = JSON.parse(raw);
    if (
      !exact(value, ["mode", "measurements"]) ||
      value.mode !== "replay" ||
      !object(value.measurements)
    ) {
      return { status: "unavailable" };
    }
    const entries = Object.entries(value.measurements);
    if (!entries.length) return { status: "missing" };
    if (!entries.every(([key, count]) => measurement(key, count))) return { status: "unavailable" };
    return { status: "ready", data: Object.freeze(value.measurements as Metrics["measurements"]) };
  } catch {
    return { status: "unavailable" };
  }
}
