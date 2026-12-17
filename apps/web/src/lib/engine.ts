"use client";

import type {
  Account,
  Alertness,
  Approval,
  Attack,
  Built,
  EngineEvent,
  Enrollment,
  Frame,
  Prompt,
  Reissued,
  Requests,
  Resolution,
  Run,
  Source,
  Sources,
  Submitted,
} from "@noha/protocol";
import { useEffect, useState } from "react";

import { engineOrigin as base, pairing } from "./loopback";

type Kind = EngineEvent["type"];
type Data<K extends Kind> = Extract<EngineEvent, { type: K }>["data"];
type Latest = { [K in Kind]?: Data<K> };
type Connection = "connecting" | "online" | "reconnecting";
export type Snapshot = {
  connection: Connection;
  latest: Latest;
  recent: EngineEvent[];
  beats: number[];
  frames: Frame[];
};

const empty: Snapshot = {
  connection: "connecting",
  latest: {},
  recent: [],
  beats: [],
  frames: [],
};

/** Reset stale state if the local engine restarts or changes mode. */
export function useEngine(retryKey = 0): Snapshot {
  const [state, setState] = useState(empty);
  useEffect(() => {
    if (retryKey) setState(empty);
    let disposed = false;
    let retry: ReturnType<typeof setTimeout>;
    let socket: WebSocket;
    function connect() {
      socket = new WebSocket(`${base.replace("http:", "ws:")}/ws?history=1`);
      const key = pairing();
      socket.onopen = () => {
        if (!disposed && key) socket.send(key);
      };
      socket.onmessage = ({ data }) => {
        if (disposed) return;
        try {
          const event: EngineEvent = JSON.parse(data);
          if (
            !event.data ||
            !Number.isSafeInteger(event.ts) ||
            !["mock", "replay", "live"].includes(event.mode)
          )
            throw Error();
          if (
            event.type === "system.mode" &&
            (event.data.mode !== event.mode ||
              !Array.isArray(event.data.labels) ||
              event.data.labels.some((label) => typeof label !== "string"))
          )
            throw Error();
          if (event.type === "eeg.frame" && event.mode !== "mock") throw Error();
          setState((previous) => {
            const current = event.type === "system.mode" ? empty : previous;
            if (event.type !== "system.mode" && event.mode !== current.latest["system.mode"]?.mode)
              return current;
            return {
              connection: "online",
              frames:
                event.type === "eeg.frame" && event.mode === "mock"
                  ? [...current.frames, event.data].slice(-17)
                  : current.frames,
              beats:
                event.type === "chain.heartbeat"
                  ? [
                      ...current.beats.filter((x) => x > event.ts - 400000),
                      event.data.lastAt,
                    ].slice(-24)
                  : current.beats,
              latest: { ...current.latest, [event.type]: event.data },
              recent:
                event.type === "eeg.frame"
                  ? current.recent
                  : [event, ...current.recent].slice(0, 24),
            };
          });
        } catch {
          socket.close(4000, "Invalid event");
        }
      };
      socket.onclose = () => {
        if (!disposed) {
          setState({ ...empty, connection: "reconnecting" });
          retry = setTimeout(connect, 1500);
        }
      };
    }
    connect();
    return () => {
      disposed = true;
      clearTimeout(retry);
      socket.close();
    };
  }, [retryKey]);
  return state;
}

type Mode = { mode: string };
async function local<T extends Mode = Mode>(
  path: string,
  body?: object,
  method = "POST",
): Promise<T> {
  const response = await fetch(base + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
    signal: AbortSignal.timeout(5000),
    cache: "no-store",
  });
  const data = await response.json();
  if (data.mode !== "mock") throw Error("Connect the mock engine with make dev.");
  if (!response.ok)
    throw Error(typeof data.detail === "string" ? data.detail : "The engine refused this step.");
  return data;
}

export const mock = {
  account: () => local<Account>("/account", undefined, "GET"),
  requests: () => local<Requests>("/agent/requests", undefined, "GET"),
  sources: () => local<Sources>("/sources", undefined, "GET"),
  choose: (source: Source) => local<Sources>("/session/source", source),
  start: () => local<Enrollment>("/enroll/start"),
  finish: () => local<Enrollment>("/enroll/finish"),
  reissue: () => local<Reissued>("/credential/reissue"),
  challenge: () => local<Prompt>("/liveness/challenge"),
  remove: () => local("/mock/headset-off"),
  poor: () => local("/mock/poor-contact"),
  alertness: (state: Alertness["state"]) => local("/mock/alertness", { state }),
  reset: (empty = false) => local(`/mock/reset?empty=${empty}`),
  attack: (scenario: Attack["scenario"]) => local<Run>(`/attacks/${scenario}/run`),
  build: (amount: string, recipient: string) =>
    local<Built>("/intents", { kind: "transfer", params: { amount, recipient, asset: "XLM" } }),
  approve: (id: string) => local<Approval>(`/intents/${encodeURIComponent(id)}/approve`),
  submit: (id: string) => local<Submitted>(`/intents/${encodeURIComponent(id)}/submit`),
  resolve: (id: string, decision: "approve" | "deny") =>
    local<Resolution>(`/agent/requests/${encodeURIComponent(id)}/${decision}`),
  merchant: (name: string) => local<Account>("/agent/merchants", { name }),
};
