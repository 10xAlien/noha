import type { Prompt, Source } from "@noha/protocol";
import { useEffect, useRef, useState } from "react";
import { useApp } from "@/lib/app";
import { mock } from "@/lib/engine";

export function useAction() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const pending = useRef(false);
  async function run(action: () => Promise<unknown>) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Reconnect the engine and retry.");
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  return { run, error, busy, setError };
}

export function useSubjects() {
  const [sources, setSources] = useState<Source[]>([]);
  const [index, select] = useState(0);
  const [failed, fail] = useState(false);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    if (attempt > 0) fail(false);
    let active = true;
    mock
      .sources()
      .then((data) => {
        if (active) {
          setSources(data.sources);
          fail(false);
        }
      })
      .catch(() => {
        if (active) fail(true);
      });
    return () => {
      active = false;
    };
  }, [attempt]);
  return {
    sources,
    index,
    source: sources[index],
    select,
    failed,
    retry: () => retry(attempt + 1),
  };
}

/** A successful check needs its own challenge result and current presence. */
export function useChallenge() {
  const { latest, present } = useApp();
  const [prompt, setPrompt] = useState<Prompt>();
  const [ready, setReady] = useState(false);
  const [expired, setExpired] = useState(false);
  const result = latest["liveness.result"];
  useEffect(() => {
    if (!prompt) return;
    const timer = setTimeout(() => setReady(true), 1500);
    const timeout = setTimeout(() => setExpired(true), Math.max(0, prompt.deadline - Date.now()));
    return () => {
      clearTimeout(timer);
      clearTimeout(timeout);
    };
  }, [prompt]);
  function clear() {
    setPrompt(undefined);
    setReady(false);
    setExpired(false);
  }
  async function start() {
    clear();
    setPrompt(await mock.challenge());
  }
  const matches = prompt && result?.id === prompt.challengeId;
  const verified = !!(matches && ready && result.passed && present);
  const failed = !!(prompt && ready && !verified && (expired || matches));
  return { start, clear, verified, failed, prompt };
}
