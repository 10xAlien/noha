import { sha256 } from "@noble/hashes/sha2.js";
import { bytesToHex } from "@noble/hashes/utils.js";
import manifest from "./replay-manifest.json";

export const participants = manifest.participants;
const recordings: Record<number, number[]> = manifest.visits;
export const visits = (person: number) => recordings[person] ?? [];
export const replaySHA256 = manifest.sha256;
export const wakeSource = "BOAS 8 · separate 80 s replay";
export const cutoff = 0.85;

type Reading = {
  person: number;
  visit: number;
  day: number;
  epochs: [number, number];
  vectors: [number[], number[]];
};

type Replay = {
  recordings: Reading[];
  wake: { cutoff: number; pairs: [number, number][] };
};

/** Someone else's recording, or a reading that does not fit. Refusing it is the wallet at work. */
export class Mismatch extends Error {}

let cache: Replay | undefined;

async function load(): Promise<Replay> {
  if (cache) return cache;
  const response = await fetch("/evidence/replay-v1.json").catch(() => undefined);
  if (!response?.ok) throw Error("Replay unavailable. Check your connection and try again.");
  const bytes = new Uint8Array(await response.arrayBuffer());
  if (bytesToHex(sha256(bytes)) !== replaySHA256)
    throw Error("Replay checksum failed. Reload to check for an update.");
  cache = JSON.parse(new TextDecoder().decode(bytes)) as Replay;
  return cache;
}

function read(replay: Replay, person: number, visit: number) {
  const input = replay.recordings.find((r) => r.person === person && r.visit === visit);
  if (!input) throw Error("Choose an available recording for this participant.");
  return input;
}

// The two readings are disjoint sets of clean, interleaved four-second epochs.
function score(template: Reading, sample: Reading, slot: 0 | 1) {
  if (sample.day <= template.day || sample.epochs[slot] < 24) return 0;
  const x = sample.vectors[slot];
  const norm = Math.hypot(...x);
  if (!norm) return 0;
  return Math.min(
    ...template.vectors.map(
      (y) => x.reduce((sum, v, i) => sum + v * (y[i] ?? 0), 0) / (norm * Math.hypot(...y)),
    ),
  );
}

export function awake(wake: Replay["wake"]) {
  // All eleven pairs of adjacent 30 s windows, spaced 2 s apart, through confirmation.
  return (
    wake.cutoff >= 4 &&
    wake.pairs.length === 11 &&
    wake.pairs.every(([a, b]) => a >= wake.cutoff && b >= wake.cutoff)
  );
}

export async function enrollment(person: number) {
  return read(await load(), person, 2);
}

export async function replayProbe(template: Reading, person: number, visit: number) {
  const replay = await load();
  const sample = read(replay, person, visit);
  function match(slot: 0 | 1) {
    const value = score(template, sample, slot);
    if (!(value >= cutoff))
      throw new Mismatch("EEG did not match. Choose a later visit of the enrolled participant.");
    if (!awake(replay.wake)) throw Error("Wake check failed. Signing is locked.");
    return value;
  }
  return {
    day: sample.day - template.day,
    epochs: sample.epochs,
    score: match(0),
    checkSigning: () => match(1),
    awake: () => awake(replay.wake),
    checkInput(scenario: "impostor" | "replay" | "synthetic" | "edited") {
      const other = replay.recordings.find((r) => r.person !== template.person && r.visit > 2);
      if (!other) throw Error("Missing comparison recording.");
      // Same signal checks as the real matcher. Each negative needs a passing baseline.
      match(0);
      const invalid: Reading = { ...sample, vectors: structuredClone(sample.vectors) };
      let detail: string;
      switch (scenario) {
        case "impostor":
          Object.assign(invalid, other);
          detail = "A different participant failed the enrollment match.";
          break;
        case "replay":
          Object.assign(invalid, template);
          detail = "The original enrollment recording failed the later-visit check.";
          break;
        case "synthetic":
          invalid.vectors[0].fill(0);
          detail = "An all-zero feature vector failed the signal check.";
          break;
        case "edited":
          invalid.vectors[0].reverse();
          detail = "Reordered spectral features failed the enrollment match.";
          break;
      }
      if (!(score(template, invalid, 0) < cutoff))
        throw Error("An invalid reading passed. No transaction submitted.");
      return detail;
    },
  };
}
