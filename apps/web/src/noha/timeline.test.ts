import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Timeline, track } from "./timeline";

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "performance"] });
});
afterEach(() => {
  vi.useRealTimers();
});

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

test("beats wait for slow work, and everything after them moves back by the same time", async () => {
  const seen: [string, number][] = [];
  const start = performance.now();
  const mark = (name: string) => seen.push([name, performance.now() - start]);
  const work = track<"signed", string>(async (reached) => {
    await wait(700);
    reached("signed");
    await wait(300);
    return "receipt";
  });
  const t = new Timeline();
  const play = (async () => {
    await t.at(100);
    mark("first");
    await t.at(400, work.reached("signed"));
    mark("signed");
    await t.at(600);
    mark("next");
    mark(await t.at(650, work.done));
  })();
  await vi.advanceTimersByTimeAsync(5000);
  await play;
  expect(seen).toEqual([
    ["first", 100],
    ["signed", 700],
    ["next", 900],
    ["receipt", 1000],
  ]);
});

test("fast work never pulls a beat forward", async () => {
  const work = track(async () => "done");
  const t = new Timeline();
  const start = performance.now();
  const beat = t.at(500, work.done).then(() => performance.now() - start);
  await vi.advanceTimersByTimeAsync(5000);
  expect(await beat).toBe(500);
});

test("a stage still ahead fails with the work, and a cancelled timeline stops", async () => {
  const work = track<"signed", void>(async () => {
    await wait(50);
    throw Error("Testnet is busy.");
  });
  const failed = new Timeline().at(10, work.reached("signed")).catch((e: Error) => e.message);
  const t = new Timeline();
  const stopped = t.at(1000).catch((e: Error) => e.message);
  await vi.advanceTimersByTimeAsync(100);
  t.cancel();
  expect(await failed).toBe("Testnet is busy.");
  expect(await stopped).toBe("cancelled");
  await expect(t.at(0)).rejects.toThrow("cancelled");
});
