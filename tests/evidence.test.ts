import { readFileSync } from "node:fs";
import { afterEach, expect, test, vi } from "vitest";
import { getReplayMetrics, subscribeReplayControls } from "../apps/web/src/lib/evidence";
import { recordedRates } from "./recorded-rates";

const archived =
  "Archived controls • includes historical testnet receipts • positive_ steps are legitimate";
const absent = "Archived controls unavailable";
const controls: Record<string, unknown>[] = JSON.parse(
  readFileSync(new URL("../ml/metrics/attacks.json", import.meta.url), "utf8"),
);
const quality = { perChannel: { AF7: 0.4, AF8: 0.5, TP9: 0.6, TP10: 0.7 }, overall: 0.55 };
const unavailable = { status: "unavailable" };

class Channel {
  static latest: Channel;
  onmessage?: (event: { data: string }) => void;
  onclose?: () => void;
  close = vi.fn();
  send = vi.fn();
  constructor(readonly url: string) {
    Channel.latest = this;
  }
  event(type: string, data: unknown, mode = "replay") {
    this.onmessage?.({ data: JSON.stringify({ type, data, mode, ts: 123 }) });
  }
  mode(marker = archived) {
    this.event("system.mode", { mode: "replay", labels: ["REPLAYED", marker] });
  }
  end() {
    this.event("eeg.quality", quality);
  }
}

function subscribe() {
  vi.stubGlobal("WebSocket", Channel);
  const onResult = vi.fn();
  const dispose = subscribeReplayControls(onResult);
  return { ws: Channel.latest, dispose, onResult };
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test("publishes the ten pinned replay controls once, after checking the batch boundary", async () => {
  const { ws, onResult, dispose } = subscribe();
  expect(ws.url).toBe("ws://127.0.0.1:8787/ws?evidence=1");
  ws.mode();
  for (const row of controls) {
    ws.event("attack.step", Object.fromEntries(Object.entries(row).reverse()));
  }
  expect(onResult).not.toHaveBeenCalled();
  ws.end();
  await vi.waitFor(() => expect(onResult).toHaveBeenCalledOnce());
  expect(onResult).toHaveBeenCalledWith({ status: "ready", data: controls });
  expect(Object.isFrozen(onResult.mock.calls[0]?.[0].data)).toBe(true);
  expect(Object.isFrozen(onResult.mock.calls[0]?.[0].data[0])).toBe(true);
  ws.end();
  dispose();
  expect(onResult).toHaveBeenCalledOnce();
  expect(ws.close).toHaveBeenCalledOnce();
  expect(ws.send).not.toHaveBeenCalled();
});

test("a replay explicitly announcing an absent archive may return missing", () => {
  const { ws, onResult } = subscribe();
  ws.mode(absent);
  ws.end();
  expect(onResult).toHaveBeenCalledWith({ status: "missing" });
});

test("fails closed on unsupported modes, interruptions, mixed streams and partial batches", () => {
  const invalid: ((ws: Channel) => void)[] = [
    (ws) => ws.onmessage?.({ data: "bad json" }),
    (ws) => ws.event("attack.step", controls[0]),
    (ws) => ws.event("system.mode", { mode: "mock", labels: [archived] }),
    (ws) => ws.event("system.mode", { mode: "replay", labels: [archived] }, "live"),
    (ws) => ws.event("system.mode", { mode: "replay", labels: [archived, absent] }),
    (ws) => ws.mode("unknown"),
    (ws) => {
      ws.mode(absent);
      ws.event("attack.step", controls[0]);
    },
    (ws) => {
      ws.mode();
      ws.event("attack.step", controls[0], "mock");
    },
    (ws) => {
      ws.mode();
      ws.event("attack.step", { ...controls[0], diagnostic: "extra" });
    },
    (ws) => {
      ws.mode();
      ws.mode();
    },
    (ws) => {
      ws.mode();
      ws.event("attack.step", controls[0]);
      ws.end();
    },
    (ws) => {
      ws.mode();
      ws.onclose?.();
    },
    (ws) => {
      ws.mode();
      for (const row of [...controls, controls[0]]) ws.event("attack.step", row);
    },
  ];
  for (const send of invalid) {
    const { ws, onResult } = subscribe();
    send(ws);
    expect(onResult).toHaveBeenCalledWith(unavailable);
    expect(ws.close).toHaveBeenCalledOnce();
  }
});

test("refuses changed order, duplicates, hashes and unreviewed prose", async () => {
  for (const rows of [
    [...controls].reverse(),
    [controls[1], ...controls.slice(1)],
    [{ ...controls[0], hash: "0".repeat(64) }, ...controls.slice(1)],
    [{ ...controls[0], detail: "changed" }, ...controls.slice(1)],
  ]) {
    const { ws, onResult } = subscribe();
    ws.mode();
    for (const row of rows) ws.event("attack.step", row);
    ws.end();
    await vi.waitFor(() => expect(onResult).toHaveBeenCalledWith(unavailable));
  }
});

test("timeouts report unavailable while teardown suppresses callbacks", () => {
  vi.useFakeTimers();
  const pending = subscribe();
  pending.ws.mode();
  const disposed = subscribe();
  disposed.dispose();
  vi.advanceTimersByTime(5001);
  expect(pending.onResult).toHaveBeenCalledWith(unavailable);
  expect(disposed.onResult).not.toHaveBeenCalled();
  expect(disposed.ws.close).toHaveBeenCalledOnce();
});

test("fetches known replay measurements and ranges using a single read-only request", async () => {
  const measurements = {
    metric_20s_far: 0.008333,
    reference_4s_genuine_trials: 240,
    crossday_memory_cap61_paired_owners_at_least_two: 11,
    crossday_sealed_four_weighted_same_verified_min: 65,
    crossday_sealed_four_weighted_same_verified_max: 67,
    crossday_sealed_four_weighted_other_verified: 0,
    crossday_sealed_four_weighted_owners_all: 10,
    crossday_sealed_four_extended_same_verified_min: 62,
    crossday_sealed_four_extended_owners_both_final_max: 12,
    crossday_sealed_four_extended_same_unusable: 1,
    crossday_sealed_four_extended_other_unusable: 14,
    crossday_sealed_four_margin_same_verified_max: 58,
    crossday_sealed_four_joint_final_same_verified_min: 20,
    crossday_sealed_four_joint_final_same_verified_max: 21,
    external_longterm_four_joint_other_verified_max: 65,
    external_holdout_four_joint_visit3_same_verified: 7,
    external_holdout_four_joint_other_verified: 0,
  };
  const fetch = vi.fn().mockResolvedValue(Response.json({ mode: "replay", measurements }));
  vi.stubGlobal("fetch", fetch);
  const result = await getReplayMetrics(new AbortController().signal);
  expect(result).toEqual({ status: "ready", data: measurements });
  expect(fetch).toHaveBeenCalledOnce();
  expect(fetch).toHaveBeenCalledWith(
    "http://127.0.0.1:8787/metrics",
    expect.objectContaining({
      method: "GET",
      credentials: "omit",
      cache: "no-store",
      redirect: "error",
    }),
  );
});

test("only a valid empty replay metrics report counts as missing", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(Response.json({ mode: "replay", measurements: {} })),
  );
  expect(await getReplayMetrics()).toEqual({ status: "missing" });
  for (const reply of [
    new Response("error", { status: 503 }),
    new Response("malformed"),
    Response.json({ mode: "mock", measurements: {} }),
    Response.json({ mode: "live", measurements: {} }),
    Response.json({ mode: "replay", measurements: [] }),
    Response.json({ mode: "replay", measurements: { metric_20s_eer: 1.1 } }),
    Response.json({ mode: "replay", measurements: { metric_20s_far: "0" } }),
    Response.json({
      mode: "replay",
      measurements: { external_holdout_four_joint_owners_all: 2.5 },
    }),
    Response.json({ mode: "replay", measurements: { external_holdout_four_joint_cutoff: 1 } }),
    Response.json({ mode: "replay", measurements: { crossday_sealed_four_extended_cutoff: 1 } }),
    Response.json({ mode: "replay", measurements: { crossday_sealed_four_margin_owner: 1 } }),
    Response.json({
      mode: "replay",
      measurements: { crossday_sealed_four_weighted_other_unusable: -1 },
    }),
    Response.json({ mode: "replay", measurements: {}, individual: "private" }),
  ]) {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(reply));
    expect(await getReplayMetrics()).toEqual(unavailable);
  }
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  expect(await getReplayMetrics()).toEqual(unavailable);
});

test("status, developer links and UI receipts match the shipped evidence", () => {
  const read = (path: string) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");
  const readme = read("README.md");
  const site = ["kit.tsx", "page.tsx", "pages.tsx", "steps.tsx"]
    .map((f) => read(`apps/web/src/app/site/${f}`))
    .join("\n");
  const submission = read("docs/submission.md");
  const docs = `${readme}\n${submission}\n${site}\n${read("apps/web/src/app/demo/page.tsx")}`;
  const journal = read("docs/TRANSACTIONS.md");
  const receipts = read("docs/BROWSER_RECEIPTS.md");
  const onchain = read("docs/onchain.md");
  const checksums = read("contracts/release/SHA256SUMS");
  const eeg = JSON.parse(read("deployments/eeg.json"));
  const browser = JSON.parse(read("deployments/console.json"));
  const muse = JSON.parse(read("deployments/muse-console.json"));
  const singleDate = JSON.parse(read("deployments/muse-v4-console.json"));
  const guarded = JSON.parse(read("deployments/guarded.json"));
  const expiry = JSON.parse(read("deployments/expiry.json"));
  const contracts: Record<
    "account" | "allowlist" | "factory" | "verifier" | "presence" | "spending",
    { contractId: string }
  > = JSON.parse(read("deployments/testnet.json")).contracts;
  // The account that this release made. The receipts guide lists it with each of its transactions.
  const release = receipts.match(/\*\*Smart account\*\* \[`(C[A-Z2-7]{55})`\]/)?.[1] ?? "";
  const expected = [
    release,
    browser.wallet,
    muse.wallet,
    singleDate.wallet,
    guarded.wallet,
    guarded.token,
    eeg.wallet,
    expiry.wallet,
    contracts.verifier.contractId,
    contracts.presence.contractId,
    contracts.spending.contractId,
    contracts.account.contractId,
    contracts.factory.contractId,
    contracts.allowlist.contractId,
  ];
  expect(new Set(readme.match(/\bC[A-Z2-7]{55}\b/g))).toEqual(new Set(expected));
  for (const id of submission.match(/\bC[A-Z2-7]{55}\b/g) ?? []) expect(expected).toContain(id);
  for (const id of [
    muse.receipts.payment.hash,
    singleDate.receipts.payment.hash,
    guarded.receipts.revoke.hash,
    browser.receipts.heartbeat.hash,
    browser.receipts.payment.hash,
    eeg.receipts.heartbeat.hash,
    eeg.receipts.payment.hash,
    expiry.receipts.expired.hash,
  ]) {
    expect(readme).toContain(id);
  }
  expect(site).toContain(expiry.receipts.invalidSignature.hash);
  for (const hash of docs.match(/\b[0-9a-f]{64}\b/g) ?? [])
    expect(`${journal}\n${receipts}`).toContain(hash);
  expect(onchain).toContain(release);
  for (const name of ["noha_guarded", "mldsa_verifier"]) {
    const code = checksums.match(new RegExp(`^([0-9a-f]{64}) +${name}\\.wasm$`, "m"))?.[1] ?? name;
    expect(onchain).toContain(code);
    expect(readme).toContain(`${code.slice(0, 8)}…${code.slice(-8)}`);
  }
  const targets = read("Makefile")
    .split("\n")
    .filter((s) => /^[a-z][a-z0-9 -]*:/.test(s))
    .flatMap((s) => s.split(":")[0]?.split(" ") ?? []);
  for (const [, name] of docs.matchAll(/\bmake ([a-z]+(?:-[a-z0-9]+)*)\b/g))
    expect(targets).toContain(name);
});
test("public headlines include every replay run and research retains earlier false accepts", () => {
  const read = (path: string) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");
  const current = recordedRates("weighted");
  const readme = read("README.md");
  expect(readme).toContain(current.owner);
  expect(readme).toContain(current.other);
  expect(read("apps/web/src/app/site/page.tsx")).toContain(current.both);
  const research = read("apps/web/src/app/site/pages.tsx");
  for (const model of [
    "weighted",
    "extended",
    "margin",
    "mixed",
    "phase",
    "dortmund",
    "heroic",
    "reserved",
    "reserved-weighted",
  ]) {
    const rates = recordedRates(model);
    expect(research).toContain(rates.owner);
    expect(research).toContain(rates.other);
    expect(research).toContain(rates.every);
  }
});

test("v7 reports distinguish cross-day replay, two-date repeats and transfer errors", () => {
  const read = (path: string) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");
  const report = JSON.parse(read("ml/metrics/muse-v7.json"));
  const repeat = JSON.parse(read("ml/metrics/muse-v7-repeat.json"));
  const headline = read("README.md");
  const details = read("docs/metrics.md");
  for (const key of ["lab", "field"]) {
    const row = report[key];
    expect(row.verified_pairs_every_run.length).toBe(row.stable_people);
    expect(row.wrong_matches).toBe(0);
    expect(headline).toContain(`${row.stable_people}/${row.people}`);
    expect(headline).toContain(`${row.wrong_matches}/${row.wrong_usable}`);
  }
  for (const key of ["universe_other_lab1", "universe_against_heroic", "universe_against_ahn"]) {
    expect(report.checks[key].replay_matches).toBe(0);
  }
  expect(repeat.wrong_matches).toBe(0);
  expect(details).toContain(`${repeat.stable_people}/${repeat.eligible}`);
  const transfer = report.checks.heroic;
  expect(details).toContain(`${transfer.replay_matches}/${transfer.wrong_usable}`);
  for (const file of ["muse-v7.json", "muse-v7-repeat.json"])
    expect(read(`apps/web/public/evidence/${file}`)).toBe(read(`ml/metrics/${file}`));
});
