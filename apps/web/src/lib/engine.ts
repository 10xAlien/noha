"use client";

import type { Approval, Built, EngineEvent, Intent, Prompt, Run, Submitted } from "@noha/protocol";
import { useEffect, useState } from "react";

const base = "http://127.0.0.1:8787";
type Kind = EngineEvent["type"];
type Data<K extends Kind> = Extract<EngineEvent, { type: K }>["data"];
type Latest = { [K in Kind]?: Data<K> };
type Connection = "connecting" | "online" | "reconnecting";
type Snapshot = {
  connection: Connection;
  latest: Latest;
  recent: EngineEvent[];
};

const empty: Snapshot = { connection: "connecting", latest: {}, recent: [] };

/** Reset stale state if the local engine restarts or changes mode. */
export function useEngine(): Snapshot {
  const [state, setState] = useState(empty);
  useEffect(() => {
    let disposed = false;
    let retry: ReturnType<typeof setTimeout>;
    let socket: WebSocket;
    function connect() {
      socket = new WebSocket(`${base.replace("http:", "ws:")}/ws`);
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
          if (event.type === "eeg.frame" && event.mode !== "mock") throw Error();
          setState((previous) => {
            const current = event.type === "system.mode" ? empty : previous;
            if (event.type !== "system.mode" && event.mode !== current.latest["system.mode"]?.mode)
              return current;
            return {
              connection: "online",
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
  }, []);
  return state;
}

async function simulate<T extends { mode: string }>(path: string, body?: Intent): Promise<T> {
  const response = await fetch(base + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok)
    throw new Error(`Mock refused this step (${response.status}). Check presence and retry.`);
  const result: T = await response.json();
  if (result.mode !== "mock") throw new Error("Unexpected engine mode");
  return result;
}

/** Rehearse UI transitions on the mock service only. No keys enter the browser. */
export const mock = {
  challenge: () => simulate<Prompt>("/liveness/challenge"),
  remove: () => simulate("/mock/headset-off"),
  impostor: () => simulate<Run>("/attacks/impostor/run"),
  async transfer() {
    const intent = await simulate<Built>("/intents", {
      kind: "transfer",
      params: { amount: "1", asset: "XLM", recipient: "Orbit Books" },
    });
    const url = `/intents/${encodeURIComponent(intent.intentId)}`;
    await simulate<Approval>(`${url}/approve`);
    return simulate<Submitted>(`${url}/submit`);
  },
};
