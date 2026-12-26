/*
 * A choreography that waits for real work.
 *
 *   const work = track((reached) => wallet.send(payment, reached));
 *   const t = new Timeline();
 *   await t.at(380, work.reached('matched'));   // 380 ms after the press, or later if the match takes longer
 *   …move something…
 *   await t.at(1420);                           // 1040 ms after the line above, however long it waited
 */

export class Timeline {
  cancelled = false;
  /** how long ago the last beat was due, in ms */
  get late() {
    return performance.now() - this.due;
  }

  private due = 0;
  private readonly start = performance.now();
  private held = 0;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private stop: (() => void) | undefined;

  /** `pace` scales every beat: 1 is full speed */
  constructor(private readonly pace = 1) {}

  /** Resolves at this beat, once `until` has resolved too. Rejects if the timeline is cancelled or the work fails. */
  async at(ms: number): Promise<undefined>;
  async at<T>(ms: number, until: Promise<T>): Promise<T>;
  async at<T>(ms: number, until?: Promise<T>): Promise<T | undefined> {
    this.due = this.start + this.held + ms * this.pace;
    await this.sleep(this.due - performance.now());
    if (!until) return;
    const from = performance.now();
    const value = await until;
    if (this.cancelled) throw new Error("cancelled");
    const held = performance.now() - from;
    this.held += held;
    this.due += held;
    return value;
  }

  cancel() {
    this.cancelled = true;
    clearTimeout(this.timer);
    this.stop?.();
  }

  private sleep(ms: number) {
    return new Promise<void>((resolve, reject) => {
      if (this.cancelled) return reject(new Error("cancelled"));
      this.stop = () => reject(new Error("cancelled"));
      this.timer = setTimeout(resolve, Math.max(0, ms));
    });
  }
}

export interface Work<Stage extends string, T> {
  /** the finished result */
  done: Promise<T>;
  /** resolves when the work reports this stage, or finishes; rejects if it fails first */
  reached(stage: Stage): Promise<void>;
}

/** Starts the work now and lets a timeline wait for its stages. */
export function track<Stage extends string, T>(
  run: (reached: (stage: Stage) => void) => Promise<T>,
): Work<Stage, T> {
  const passed = new Set<Stage>(),
    waiting = new Map<Stage, () => void>();
  const done = Promise.resolve().then(() =>
    run((stage) => {
      passed.add(stage);
      waiting.get(stage)?.();
    }),
  );
  done.catch(() => {}); // the timeline reports the failure at its next waiting beat
  return {
    done,
    reached: (stage) => {
      if (passed.has(stage)) return Promise.resolve();
      const p = new Promise<void>((resolve, reject) => {
        waiting.set(stage, resolve);
        done.then(() => resolve(), reject);
      });
      p.catch(() => {});
      return p;
    },
  };
}
