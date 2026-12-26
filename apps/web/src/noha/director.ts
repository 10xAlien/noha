/*
 * The director decides what is on screen and moves everything that has to survive a change of screen: the
 * signal, the number, the one button and the pill that becomes the sidebar. It is plain TypeScript with no
 * React in it, so components can be rewritten without touching the motion.
 *
 *   go(screen)            change screen: words sweep, the signal moves to its new pose
 *   enroll() … approve()  play a choreography around a real wallet call
 *   sync()                show the wallet's latest numbers. Called on the beat, so numbers land with the signal
 */
import { decimal } from "../lib/amount";
import { ATTACKS } from "./attacks";
import { figure } from "./figure";
import { isAddress, money, parse, signed, xlm } from "./format";
import { lanesAt, reveal, story } from "./lanes";
import {
  type Box,
  edges,
  hasFigure,
  isApp,
  isDocked,
  lineLeft,
  lineTop,
  poseFor,
  room,
  type Screen,
  share,
  sizeOf,
  stage,
} from "./poses";
import { modules } from "./qr";
import { type EaseName, type LedgerEvent, NohaSignal, spike } from "./signal";
import { Timeline, track } from "./timeline";
import { BEATS, CALM, MOVES, TUMBLER } from "./timings";
import { TOUR } from "./tour";
import type { AgentState, NohaWallet, Problem, Receipt, Scenario, WalletState } from "./wallet";

export type Busy =
  | ""
  | "open"
  | "enroll"
  | "restore"
  | "unlock"
  | "create"
  | "approve"
  | "renew"
  | "agent"
  | "revoke"
  | "fund"
  | "backup"
  | "reset";

/** Why a step failed, and which one, so the button can offer it again. */
export interface Trouble extends Problem {
  from: Busy;
}

/** The transaction that settled a step, and which one, so its link stands beside it. */
export interface Proof extends Receipt {
  from: Busy;
}

export interface UiState {
  screen: Screen;
  /** the screen being swept away, or '' at rest */
  prev: Screen | "";
  /** the wallet as shown. It trails the real wallet until the next beat */
  data: WalletState;
  /** transactions that landed with the last sync: they fade in */
  fresh: string[];
  /** why this address cannot open a wallet at all, or '' */
  stopped: string;

  person: number;
  guest: number;
  visit: number;
  refused: boolean;
  /** the agent's daily limit, as typed */
  allowance: string;

  amount: string;
  to: string;
  nudge: string;
  /** the last step that testnet confirmed */
  receipt: Proof | null;

  agentAmount: string;
  note: string;
  /** a question that one more press answers */
  asking: "" | "revoke" | "reset";

  file: File | null;
  code: string;
  missing: "" | "file" | "code";
  /** recovery code just issued, while it is on screen */
  backup: string;

  busy: Busy;
  /** what the button says while it is busy */
  label: string;
  error: Trouble | null;
  beating: boolean;
  /** seconds left of the heartbeat */
  left: number;

  /** attacks waiting their turn, the one that runs, the last one that finished, and what went wrong */
  lab: { queue: Scenario[]; now: Scenario | ""; told: Scenario | ""; error: Problem | null };
  copied: "" | "address" | "code" | "failed";
  funded: boolean;
  spin: boolean;
  /** the participant menu, or the facts as a sheet on short phones */
  menu: "" | "person" | "facts";
  /** the Transparency page over the landing page and sign-in, where there is no sidebar */
  over: "" | "open" | "shut";
  /** the step Judge Mode is on, or -1 */
  tour: number;
}

export interface DirectorOptions {
  wallet: NohaWallet;
  /** where to open */
  screen: Screen;
}

/** What happens to the address when the screen changes. */
export type Route = "push" | "replace" | "keep";

const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const CHANNEL = [0, 1, 2, 3] as const;
const rested: UiState["lab"] = { queue: [], now: "", told: "", error: null };
const nothing = { amount: "", to: "" };

const problem = (error: unknown): Problem => {
  if (!(error instanceof Error)) return { message: "That didn’t go through. Try again." };
  const { message, code, retry } = error as Error & Problem;
  return { message, code, retry };
};

/** Revoked, or past its last day. */
export const ended = (agent: AgentState) => agent.revoked || agent.until <= Date.now();

/** What is known about the heartbeat. Before the contract's first answer, that is nothing. */
export function presence({ beating, data }: UiState) {
  if (beating) return "Heartbeat active";
  return data.account && data.agent?.spent === null ? "Checking the ledger" : "No active heartbeat";
}

export class Director {
  state: UiState;
  readonly wallet: NohaWallet;
  /** called when the person moves to another screen, so the address can follow */
  onScreen: ((screen: Screen, replace: boolean) => void) | undefined;
  signal: NohaSignal | null = null;
  /** size of the shell in CSS pixels */
  w = 0;
  h = 0;

  /* elements that outlive a change of screen, handed over by the components */
  root: HTMLElement | null = null;
  canvas: HTMLCanvasElement | null = null;
  rail: HTMLElement | null = null;
  nav: HTMLElement | null = null;
  button: HTMLElement | null = null;
  slot: HTMLElement | null = null;
  slotPhone: HTMLElement | null = null;
  input: HTMLInputElement | null = null;

  private listeners = new Set<() => void>();
  private queue: (() => void)[] = [];
  private alive = false;
  private calm = false;
  private seen = true;
  private timeline: Timeline | null = null;
  private sweep: ReturnType<typeof setTimeout> | undefined;
  private copyTimer: ReturnType<typeof setTimeout> | undefined;
  private beatEnd = 0;
  /** the expiry that the clock already shows */
  private beatUntil: number | null = null;
  /** the vault has closed, and the words being swept away keep their numbers until they are gone */
  private closing = false;
  /** a dashboard screen that an address asked for while the vault was locked */
  private wanted: Screen | undefined;
  private starting = false;
  /** which step a failure or a receipt belongs to */
  private step: Busy = "";
  /** counts sessions, so an attack that outlives its own touches nothing in the next one */
  private session = 0;
  private opener: HTMLElement | null = null;
  private onClosed: (() => void) | undefined;
  private typing = false;
  /** when the last frame was drawn */
  private at = 0;
  private widths = { nav: 0, button: 0 };
  private sized = new WeakSet<HTMLElement>();

  constructor({ wallet, screen }: DirectorOptions) {
    this.wallet = wallet;
    const data = wallet.getState();
    this.state = {
      screen,
      prev: "",
      data,
      fresh: [],
      stopped: "",
      ...this.who(data.enrolled),
      refused: false,
      allowance: "2.00",
      ...nothing,
      nudge: "",
      receipt: null,
      agentAmount: "0.10",
      note: "",
      asking: "",
      file: null,
      code: "",
      missing: "",
      backup: "",
      busy: "",
      label: "",
      error: null,
      beating: false,
      left: 90,
      lab: rested,
      copied: "",
      funded: false,
      spin: false,
      menu: "",
      over: "",
      tour: -1,
    };
  }

  /** The person this vault belongs to, or the first one on offer, with their first later visit. */
  private who(enrolled: number | null) {
    const person = enrolled ?? this.wallet.participants[0];
    return { person, guest: person, visit: this.wallet.visits(person)[0] };
  }

  /* ---- state ------------------------------------------------------------------------------------- */

  getState = () => this.state;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  /** `after` runs once the change is on the page. */
  set(patch: Partial<UiState>, after?: () => void) {
    this.state = { ...this.state, ...patch };
    if (after) this.queue.push(after);
    for (const listener of this.listeners) listener();
  }

  /** The shell calls this after every commit. */
  committed() {
    this.fit();
    const queue = this.queue;
    this.queue = [];
    for (const f of queue) f();
  }

  /** Where someone belongs right now. */
  entry(): Screen {
    const w = this.wallet.getState();
    if (!w.ready) return "open";
    if (w.enrolled === null) return "enroll";
    if (!w.unlocked) return "unlock";
    return w.account ? "wallet" : "create";
  }

  /**
   * Dashboard screens need an open vault, and all but two of them an account. Everyone else goes where
   * they belong.
   */
  private allowed(screen: Screen | undefined): Screen {
    const { unlocked, account } = this.wallet.getState();
    if (screen === "landing") return screen;
    if (!screen || !unlocked || !isApp(screen)) return this.entry();
    return account || screen === "security" || screen === "transparency" ? screen : "create";
  }

  /** Shows the wallet's latest numbers. */
  sync(extra: Partial<UiState> = {}, after?: () => void) {
    const data = this.wallet.getState();
    const { data: before } = this.state;
    // A local receipt and the ledger's own event share a hash, so only new transactions fade in.
    const known = new Set(before.activity.map(({ hash }) => hash));
    const fresh = data.activity.filter(({ hash }) => !known.has(hash)).map(({ hash }) => hash);
    const found = data.enrolled !== null && data.enrolled !== before.enrolled;
    if (found && this.signal) this.signal.person = data.enrolled ?? 0;
    this.set(
      {
        data,
        ...(fresh.length && { fresh }),
        ...(found && this.who(data.enrolled)),
        ...(data.agent && { allowance: decimal(data.agent.limit) }),
        ...extra,
      },
      after,
    );
  }

  /** The wallet changed on its own: a poll, someone else's payment, a lock, or a reset of testnet. */
  private changed = () => {
    const { screen, busy, data } = this.state;
    if (!this.alive || this.closing || screen === "landing" || busy === "reset") return;
    const now = this.wallet.getState();
    if (screen === "open") {
      this.sync();
      if (!now.ready) return;
      this.go(this.entry(), {}, "keep");
      return this.paper();
    }
    if (data.unlocked && !now.unlocked) return this.close();
    if (busy) {
      // A choreography is running and syncs on its own beat. Only its progress shows at once.
      if (now.progress !== data.progress) this.set({ data: { ...data, progress: now.progress } });
      return;
    }
    if (now.unlocked && (isApp(screen) || screen === "create") && this.allowed(screen) !== screen) {
      this.sync();
      return this.go(this.allowed(screen), nothing, "replace");
    }
    const s = this.signal;
    const more = data.balance !== null && now.balance !== null && now.balance > data.balance;
    if (more && screen === "wallet" && s?.running) {
      // A deposit nobody pressed a button for: the pulse arrives, then the number turns.
      this.arrive(1000, () => !this.state.busy && !this.closing && this.sync());
    } else this.sync();
    this.resume();
  };

  /** A pulse runs in from the ledger and ripples through the rings. */
  private arrive(ms: number, land: () => void) {
    const s = this.signal;
    s?.set({ inn: 0 }).to({ inn: 1 }, 1100);
    this.later(() => {
      this.ripple();
      land();
    }, ms);
    this.later(() => s?.set({ inn: 0 }), 2400);
  }

  /* ---- life cycle -------------------------------------------------------------------------------- */

  mount = () => {
    const { root, canvas } = this;
    if (!root || !canvas) return () => {};
    this.alive = true;
    const s = new NohaSignal(canvas);
    const { data, person, guest, visit } = this.state;
    s.t = this.signal?.t ?? 8.2; // the same brain, not a new one. 8.2 s is a good first frame
    this.signal = s;
    s.mono = getComputedStyle(root).getPropertyValue("--mono").trim() || s.mono;
    s.person = data.enrolled ?? person;
    s.visit = this.wallet.enrollVisit;
    s.guest = guest;
    s.guestVisit = visit;
    s.tick = (now) => this.tick(now);
    this.code();

    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const onMotion = () => this.pace(motion.matches);
    this.calm = motion.matches;
    motion.addEventListener("change", onMotion);

    this.measure(true);
    const sizes = new ResizeObserver(() => this.measure());
    sizes.observe(root);
    // The drawing stays in view longer than the hero: the page scrolls it into the story.
    const view = new IntersectionObserver(([entry]) => {
      this.seen = entry?.isIntersecting ?? true;
      this.pace(this.calm);
    });
    view.observe(canvas);
    // Fonts often arrive after the first layout: measure the pills again when they do.
    const onFonts = () => {
      if (!this.alive) return;
      this.fit(true);
      if (this.calm) this.freeze();
    };
    document.fonts?.ready.then(onFonts);
    document.fonts?.addEventListener("loadingdone", onFonts);
    const seconds = setInterval(() => {
      if (!this.calm) return;
      this.tick(performance.now());
      s.draw();
    }, 1000);
    const off = this.wallet.subscribe(this.changed);

    this.seen = true;
    this.pace(this.calm);

    return () => {
      this.alive = false;
      this.timeline?.cancel();
      clearTimeout(this.sweep);
      clearInterval(seconds);
      motion.removeEventListener("change", onMotion);
      document.fonts?.removeEventListener("loadingdone", onFonts);
      sizes.disconnect();
      view.disconnect();
      off();
      s.stop();
    };
  };

  /** Runs while the shell is on screen. Holds still for Reduce Motion. */
  private pace(calm: boolean) {
    this.calm = calm;
    const s = this.signal;
    if (!s) return;
    if (calm || !this.seen) {
      s.stop();
      this.pour(0);
      if (calm) this.freeze();
    } else {
      if (this.state.screen === "landing") s.t = Math.max(s.t, story.t);
      s.start();
    }
  }

  private freeze() {
    // 9.05 s falls between two beats
    this.signal?.still(this.state.beating && this.state.screen === "wallet" ? 9.05 : 8.2);
  }

  /** The wallet's own address: read the vault, and remember which screen was asked for. */
  boot(screen?: Screen) {
    this.wanted = screen;
    void this.wallet.open().then(this.changed);
  }

  /** From the landing page to whichever step comes next, or to a screen that a link asked for. */
  start = async (screen?: Screen, route: Route = "push") => {
    if (this.starting || this.state.screen !== "landing") return;
    this.starting = true;
    this.wanted = screen;
    // The vault answers within a frame or two. Only a slow connection gets to see this.
    const slow = setTimeout(() => this.set({ busy: "open", label: "Opening" }), 160);
    await this.wallet.open();
    clearTimeout(slow);
    this.starting = false;
    if (!this.alive || this.state.screen !== "landing") return;
    this.sync();
    this.go(this.entry(), { busy: "", label: "" }, route);
  };

  /** This address cannot open a wallet. */
  stop(reason: string) {
    this.set({ stopped: reason });
  }

  /* ---- layout ------------------------------------------------------------------------------------ */

  measure(first = false) {
    const r = this.root;
    const s = this.signal;
    if (!r || !s) return;
    const w = r.clientWidth;
    const h = r.clientHeight;
    if (!w || !h || (!first && w === this.w && h === this.h)) return;
    this.w = w;
    this.h = h;
    s.size(w, h);
    s.lanes = lanesAt(w, Math.min(h, innerHeight));
    const p = stage(w, h);
    const phone = sizeOf(w) === "phone";
    const q = Math.round(
      phone ? Math.min(204, h * 0.24) : Math.min(320, Math.max(p.r * 1.72, 2 * (p.cy - 72))),
    );
    const qy = phone ? 78 + q / 2 : p.cy;
    const px = (name: string, v: number) => r.style.setProperty(name, `${v}px`);
    px("--ty", lineTop(w, h));
    px("--sx", p.cx);
    px("--sy", p.cy);
    px("--sr", p.r);
    px("--qs", q);
    px("--qy", qy);
    // the code has a quiet zone of four modules inside its tile
    const n = s.gridN;
    const side = n + 8;
    s.set({
      qx: p.cx - q / 2 + (q * 4) / side,
      qy: qy - q / 2 + (q * 4) / side,
      qs: (q * n) / side,
    });
    this.fit(true);
    if (this.state.busy || s.moving) {
      // mid-choreography or mid-move: head for the new size, keep the shape
      const { cx, cy, r: radius, ly = 0, tx0 = 0 } = this.pose(this.state.screen);
      s.aim({ cx, cy, r: radius, ly, tx0 });
    } else this.place(this.state.screen, true);
    if (this.calm) this.freeze();
    else if (!s.running) s.draw();
    this.set({});
  }

  /** QR modules for the address on show. */
  private code() {
    const s = this.signal;
    const { account } = this.state.data;
    if (!s || !account) return;
    const { n, cells } = modules(account);
    s.grid = cells;
    s.gridN = n;
  }

  /** An element's place inside the shell. */
  box(el: Element | null): Box | null {
    if (!el || !this.root) return null;
    const a = el.getBoundingClientRect();
    const b = this.root.getBoundingClientRect();
    return { x: a.left - b.left, y: a.top - b.top, w: a.width, h: a.height };
  }

  /** The small ring in the sidebar, where it will be once the sidebar has finished growing. */
  private dock(): Box | null {
    if (sizeOf(this.w) === "phone") return this.box(this.slotPhone);
    const slot = this.box(this.slot);
    const rail = this.box(this.rail);
    if (!slot || !rail) return null;
    return { ...slot, x: 14 + slot.x - rail.x, y: this.h - 14 - (rail.y + rail.h - slot.y) };
  }

  /**
   * The text the big number shows, '' while nobody knows it. On screens without the number it is what
   * comes next, so it arrives at its final size.
   */
  figureText(): { on: Screen | ""; text: string } {
    const { screen, prev, data, allowance, amount } = this.state;
    const { agent, balance } = data;
    const on = hasFigure(screen) ? screen : hasFigure(prev) ? prev : "";
    if (on === "create") return { on, text: allowance || "0" };
    if (on === "send") return { on, text: amount || "0.00" };
    if (on === "review" || on === "sent") return { on, text: money(parse(amount) ?? 0n) };
    if (on === "agent") {
      if (agent && ended(agent)) return { on, text: "0.00" };
      return { on, text: !agent || agent.spent === null ? "" : money(this.agentLeft()) };
    }
    return { on, text: balance === null ? "" : money(balance) };
  }

  /** What the agent can still spend today, in stroops. */
  agentLeft() {
    const { agent } = this.state.data;
    if (!agent || agent.spent === null || agent.spent > agent.limit) return 0n;
    return agent.limit - agent.spent;
  }

  /** Pills and the number take the size of what they hold. CSS eases the change. */
  fit(now = false) {
    for (const name of ["nav", "button"] as const) {
      const el = this[name];
      const inner = el?.firstElementChild;
      if (!el || !inner) continue;
      const w = Math.ceil(inner.getBoundingClientRect().width) + 2;
      const was = this.widths[name];
      const met = this.sized.has(el);
      if (w <= 20 || (met && was === w)) continue;
      if (now || !was || !met) {
        // The landing page's button is a link. The one that replaces it starts from its width.
        el.style.transition = "none";
        el.style.width = `${now || !was ? w : was}px`;
        void el.offsetWidth;
        el.style.transition = "";
      }
      el.style.width = `${w}px`;
      this.widths[name] = w;
      this.sized.add(el);
    }
    if (!this.w || !this.root) return;
    const { w, h } = this;
    const z = sizeOf(w);
    const e = edges(w);
    const app = isApp(this.state.screen);
    const f = figure(this.figureText().text);
    const em = f.em + 0.74; // the unit
    const cap =
      z === "wide"
        ? app
          ? Math.min(h * 0.2, h * 0.45 - 139) // very low windows: its label stays clear of the title
          : Math.min(w * 0.148, h * 0.245)
        : z === "mid"
          ? Math.min(w * 0.18, h * 0.145)
          : app
            ? Math.min(92, h * 0.112)
            : Math.min(104, h * 0.135);
    const flow = (z === "wide" ? w * 0.6 - 30 : w) - 2 * e.fl;
    const size = Math.min(cap, (app ? room(w, h, cap) : flow) / em);
    this.root.style.setProperty("--fs", `${size.toFixed(1)}px`);
    this.root.style.setProperty("--k", (size / 150).toFixed(4));
    this.root.style.setProperty("--lsb", String(f.bearing));
  }

  /** Where the words of sign-in start, from the top. An error makes them taller. */
  private words() {
    return this.box(this.root?.querySelector(".scr:not(.out)") ?? null)?.y ?? this.h;
  }

  private pose(screen: Screen) {
    const { allowance, beating, data } = this.state;
    return poseFor(screen, {
      w: this.w,
      h: this.h,
      allowance: xlm(parse(allowance) ?? 0n),
      agentLeft: xlm(this.agentLeft()),
      revoked: !!data.agent && ended(data.agent),
      beating,
      scrolled: this.scrolled(),
      dock: isDocked(screen) ? this.dock() : null,
      words: this.words(),
    });
  }

  /** Moves the signal to a screen's pose, or puts it there at once. */
  place(screen: Screen, jump = false, ms: number = MOVES.layout, ease: EaseName = "pass") {
    const s = this.signal;
    if (!s) return;
    const { beating, left } = this.state;
    const v = this.pose(screen);
    s.events = this.receipts();
    s.ledgerX = lineLeft(this.w);
    s.names = screen === "security" ? ["1", "2", "3", "4"] : null;
    if (jump) {
      if (beating) v.lit = left / 90;
      s.set(v);
      return;
    }
    if (screen === "history") s.set({ led: 0, ly: lineTop(this.w, this.h) });
    const lowest = s.v.cy + s.v.r * 0.373;
    s.to(v, ms, ease);
    if (v.tl && s.v.tl && lowest + 12 > this.words()) {
      // the traces step out while the words are written where they still are
      const { labels, tl } = v;
      s.to({ labels: 0, tl: 0 }, 220, "out");
      this.later(() => this.state.screen === screen && s.to({ labels, tl }, 700, "out"), 900);
    }
  }

  /**
   * How far the page has scrolled the brain into the story. It has poured out once the words below the hero have
   * risen to 15% down the window.
   */
  private scrolled() {
    if (this.calm || this.state.screen !== "landing" || !this.h) return 0;
    return Math.max(0, Math.min(1, scrollY / (this.h * 0.85)));
  }

  /** Follows the scroll with a little weight. Without a time it is there at once. */
  private pour(ms: number) {
    const s = this.signal;
    if (!s || this.state.screen !== "landing") return;
    const { v } = s;
    const left = this.scrolled() - v.pour;
    v.pour += ms && Math.abs(left) > 0.001 ? left * (1 - Math.exp(-ms / 250)) : left;
    story.t = s.t;
    if (story.field) story.field.style.opacity = String(reveal(v.pour));
  }

  /** Receipts on the History line: the newest sits at 88% of the width. */
  receipts(): (LedgerEvent & { key: string; text: string })[] {
    const rows = this.state.data.activity
      .filter(({ amount, kind }) => amount !== null || kind === "Account created")
      .slice(0, 7);
    const from = sizeOf(this.w) === "wide" ? 0.42 : 0.16;
    return rows.map(({ id, amount }, i) => ({
      key: id,
      x: 0.88 - (i * (0.88 - from)) / Math.max(3, rows.length - 1),
      amount: amount === null ? 0 : xlm(amount),
      text: amount === null ? "Created" : signed(amount),
    }));
  }

  /** Where each receipt's label goes, in pixels. */
  marks() {
    const w = this.w;
    if (!w) return [];
    const x0 = lineLeft(w);
    const y0 = lineTop(w, this.h);
    const spikes = this.receipts().map(({ key, x, amount, text }) => {
      const at = x0 + x * (w - x0);
      const half = text.length * 4.4;
      return { key, text, at, half, up: spike(amount), x: Math.min(at, w - half - 10) };
    });
    // On phones a label can be wider than the gap between two spikes. It gives way to a newer label and to
    // a taller spike: the list below holds every amount.
    const marks: typeof spikes = [];
    for (const one of spikes) {
      const beside = (o: typeof one) => o !== one && o.up > 0 === one.up > 0;
      const meets = marks.some(
        (o) =>
          beside(o) &&
          Math.abs(o.x - one.x) < o.half + one.half + 6 &&
          Math.abs(o.up - one.up) < 17,
      );
      const crosses = spikes.some(
        (o) => beside(o) && Math.abs(o.at - one.x) < one.half + 14 && o.up > one.up + 13,
      );
      if (!meets && !crosses) marks.push(one);
    }
    return marks.map(({ key, text, x, up }) => ({
      key,
      text,
      x: Math.round(x),
      y: Math.round(y0 - up + (up < 0 ? 30 : -13)),
    }));
  }

  /* ---- the heartbeat ------------------------------------------------------------------------------ */

  private tick(now: number) {
    const s = this.signal;
    this.pour(Math.min(500, now - this.at));
    this.at = now;
    if (!s || !this.beatEnd) return;
    const left = (this.beatEnd - performance.now()) / 1000;
    if (left <= 0) {
      this.beatEnd = 0;
      s.to({ la: 0 }, 1400);
      this.set({ beating: false });
      return;
    }
    s.v.lit = left / 90;
    const n = Math.ceil(left);
    if (n !== this.state.left) this.set({ left: n });
  }

  /** Lights the window that this device just opened: the ledger's expiry, or 90 seconds if its clock differs. */
  private beat(left = this.remaining() || 90) {
    this.beatUntil = this.wallet.getState().heartbeatUntil;
    this.beatEnd = performance.now() + left * 1000;
    this.signal?.set({ lit: left / 90 }).to({ la: 1 }, 700, "out");
    this.set({ beating: true, left: Math.ceil(left) });
  }

  private remaining() {
    const until = this.wallet.getState().heartbeatUntil ?? 0;
    return Math.max(0, Math.min(90, (until - Date.now()) / 1000));
  }

  /**
   * Follows the ledger: a heartbeat that was already running when the vault opened, that an attack left
   * behind, or that went with the account when testnet was reset.
   */
  private resume() {
    const { heartbeatUntil } = this.wallet.getState();
    if (heartbeatUntil === this.beatUntil) return;
    const left = this.remaining();
    if (left) return this.beat(left);
    if (heartbeatUntil !== null || !this.state.beating) return;
    this.quiet();
    this.set({ beating: false });
  }

  private quiet() {
    this.beatEnd = 0;
    this.beatUntil = null;
    this.signal?.to({ la: 0 }, 300);
  }

  /* ---- moving between screens --------------------------------------------------------------------- */

  go(screen: Screen, extra: Partial<UiState> = {}, route: Route = "push") {
    const { screen: prev } = this.state;
    if (route !== "keep") this.onScreen?.(screen, route === "replace");
    if (prev === screen) return this.set(extra);
    clearTimeout(this.sweep);
    this.typing = document.activeElement !== document.body;
    this.set(
      {
        prev,
        screen,
        menu: "",
        nudge: "",
        note: "",
        error: null,
        asking: "",
        copied: "",
        funded: false,
        backup: "",
        missing: "",
        ...extra,
      },
      () => {
        this.refocus();
        // The field has just left with the page, so the points it stood for are back on their waves.
        if (prev === "landing" && this.signal && this.signal.v.pour > 0.9)
          this.signal.set({ pour: 0.9 }).draw();
        this.place(
          screen,
          false,
          prev === "landing"
            ? MOVES.handoff
            : isApp(screen) !== isApp(prev)
              ? MOVES.layout
              : MOVES.page,
        );
        if (screen === "send" && this.state.tour < 0)
          this.later(() => {
            // Someone who is already typing a recipient keeps the cursor.
            if (this.state.screen !== "send" || document.activeElement instanceof HTMLInputElement)
              return;
            this.input?.focus({ preventScroll: true });
          }, 500);
      },
    );
    this.sweep = setTimeout(
      () => {
        if (!this.alive) return;
        this.closing = false;
        if (this.state.busy) this.set({ prev: "" }, this.refocus);
        else this.sync({ prev: "" }, this.refocus);
      },
      this.calm ? 80 : MOVES.sweep,
    );
  }

  /** The keyboard stays with the next step when what it was on has left the page. */
  private refocus = () => {
    if (!this.typing || document.activeElement !== document.body) return;
    const { screen } = this.state;
    const title = this.root?.querySelector<HTMLElement>(".title:not(.out)");
    (isDocked(screen) ? title : this.button)?.focus({ preventScroll: true });
  };

  /** A place in the sidebar, or a step of the tour. */
  visit = (screen: Screen) => {
    if (this.state.busy) return;
    const to = this.allowed(screen);
    if (to !== this.state.screen) this.go(to, nothing);
  };

  /** The address moved: Back, Forward or a link. An undefined screen is wherever the person belongs. */
  followRoute(screen: Screen | undefined) {
    const { screen: here, busy } = this.state;
    if (here === "landing") {
      if (screen !== "landing") void this.start(screen, "keep");
      return;
    }
    // Nothing leaves a running step. The address goes back to it instead.
    if (busy) return this.onScreen?.(here, false);
    if (screen === "landing") return this.leave("keep");
    const to = this.allowed(screen);
    this.wanted = this.wallet.getState().unlocked ? undefined : screen;
    if (to !== here) this.go(to, nothing, "keep");
    this.paper();
  }

  /** Back to the landing page. The vault closes, as it does whenever this page is left. */
  leave = (route: Route = "push") => {
    if (this.state.busy) return;
    this.closing = true;
    this.go("landing", { ...this.cleared(), over: "" }, route);
    this.wallet.lock();
    this.quiet();
  };

  /** What belongs to one session only. */
  private cleared(): Partial<UiState> {
    this.timeline?.cancel();
    this.session++;
    return {
      ...nothing,
      busy: "",
      label: "",
      beating: false,
      refused: false,
      receipt: null,
      file: null,
      code: "",
      lab: rested,
      tour: -1,
    };
  }

  /** The vault has closed: sign-in again, with the numbers still on the words that are being swept away. */
  private close(extra: Partial<UiState> = {}) {
    const { enrolled } = this.wallet.getState();
    this.closing = true;
    this.wanted = undefined;
    this.quiet();
    this.go(
      enrolled === null ? "enroll" : "unlock",
      { ...this.cleared(), ...this.who(enrolled), ...extra },
      "replace",
    );
  }

  private later(f: () => void, ms: number) {
    setTimeout(
      () => {
        if (this.alive) f();
      },
      this.calm ? Math.min(ms, 60) : ms,
    );
  }

  /* ---- choreographies ------------------------------------------------------------------------------ */

  /** Runs a choreography on its own timeline. The score starts the real work itself, on its first line. */
  private async play(
    busy: Busy,
    label: string,
    patch: Partial<UiState>,
    score: (t: Timeline, s: NohaSignal) => Promise<void>,
  ): Promise<void> {
    const s = this.signal;
    const { busy: running, lab } = this.state;
    if (!s || running === busy) return;
    if (running || lab.now) {
      const message = lab.now
        ? "An attack is still running. Stop the Attack Lab or wait for it."
        : "Another step is still running. Wait for it to finish.";
      return this.set({ error: { message, from: busy } });
    }
    this.timeline?.cancel();
    const t = new Timeline(this.calm ? CALM : 1);
    this.timeline = t;
    this.step = busy;
    if (this.closing) {
      this.closing = false;
      this.sync();
    }
    this.set({ busy, label, error: null, ...patch });
    try {
      await score(t, s);
    } catch (error) {
      if (!t.cancelled) this.fail(error);
    }
    // Anything the wallet reported meanwhile that needs another screen.
    if (!t.cancelled && !this.state.busy) this.changed();
  }

  /** The signal shakes, goes back to where it was, and the reason appears where the hint was. The button is ready again. */
  private fail(cause: unknown) {
    const s = this.signal;
    const { screen, data, asking } = this.state;
    const error = { ...problem(cause), from: this.step };
    // Erasing closes the vault first, so there is no dashboard to go back to. The question stays open.
    if (data.unlocked && !this.wallet.getState().unlocked) return this.close({ error, asking });
    if (s) {
      s.to({ shake: 1 }, 120).to({ line: 0.28 }, 200);
      this.later(() => {
        s.set({ out: 0, inn: 0 }).to({ k0: 0, k1: 0, k2: 0, k3: 0, shake: 0 }, 900, "out");
        if (this.state.screen === screen) this.place(screen, false, 900);
      }, 400);
    }
    this.sync({ busy: "", label: "", error });
  }

  /** The receipt that settled this step, kept for its link. */
  private proof = (receipt: Receipt) => ({ receipt: { ...receipt, from: this.step } });

  /** Asks before something that can't be undone. An older failure would offer it without the question. */
  ask = (asking: "revoke" | "reset") => this.set({ asking, error: null, note: "" });

  /** The answer is no. */
  keep = () => this.set({ asking: "", error: null });

  /** Runs the step that failed once more. */
  retry = () => {
    const again: Partial<Record<Busy, () => unknown>> = {
      enroll: this.enroll,
      restore: this.restore,
      unlock: this.unlock,
      create: this.create,
      approve: this.approve,
      renew: this.renew,
      agent: this.payAsAgent,
      revoke: this.revoke,
      fund: this.fund,
      backup: this.exportBackup,
      reset: this.reset,
    };
    return again[this.state.error?.from ?? ""]?.();
  };

  /** The second reading appears: dashed, turned away, not yet judged. */
  private approach() {
    this.signal
      ?.set({ k0: 0, k1: 0, k2: 0, k3: 0, shake: 0 })
      .to({ ga: 1, ringLabels: 0 }, 380, "out");
  }

  /** The rings turn home one after another. `late` keeps them evenly spaced when a timer fired late. */
  private lock(ms: number, late: number) {
    for (const k of CHANNEL)
      this.later(
        () => {
          const s = this.signal;
          if (!this.state.busy || !s) return;
          s.to({ [`k${k}`]: 1 }, ms, "click").to({ [`f${k}`]: 1 }, 90, "out", ms - 90);
          this.later(() => s.to({ [`f${k}`]: 0 }, 700, "out"), ms + 20);
        },
        k * ms * TUMBLER.overlap - late,
      );
  }

  /** All four flash together and a ripple runs outward: this reading is good. */
  private ripple() {
    const s = this.signal;
    if (!s) return;
    s.set({ wave: 0 })
      .to({ wave: 1 }, 1300, "linear")
      .to({ f0: 0.9, f1: 0.9, f2: 0.9, f3: 0.9 }, 120, "out")
      .to({ ga: 0 }, 300, "out", 160);
    this.later(() => s.to({ f0: 0, f1: 0, f2: 0, f3: 0 }, 900, "out"), 140);
  }

  /** The recording runs in and winds into four rings. */
  enroll = () =>
    this.play("enroll", "Reading", {}, async (t, s) => {
      const participant = this.state.person;
      const visit = this.wallet.enrollVisit;
      const B = BEATS.enroll;
      const work = track(() => this.wallet.enroll({ participant, visit }));
      s.person = participant;
      s.visit = visit;
      await t.at(0);
      s.to({ read: 1 }, 500, "out").to({ tr: 0 }, 900);
      await t.at(B.wind);
      for (const k of CHANNEL) s.to({ [`w${k}`]: 1 }, 1500, "pass", k * 260);
      await t.at(B.encrypting);
      this.set({ label: "Encrypting" });
      s.to({ labels: 0, tl: 0 }, 700).to({ ta: 0, read: 0 }, 500, "pass", 350);
      await t.at(B.locked, work.done);
      this.ripple();
      await t.at(B.leave);
      this.sync();
      this.go("unlock", { busy: "" });
    });

  restore = () => {
    const { file, code } = this.state;
    if (!file) return this.set({ missing: "file" });
    const key = code.replace(/\s/g, "").toLowerCase();
    if (!/^[0-9a-f]{64}$/.test(key)) return this.set({ missing: "code" });
    return this.play("restore", "Restoring", {}, async (t) => {
      await t.at(0, track(() => this.wallet.restore(file, key)).done);
      this.sync();
      this.go("unlock", { busy: "", file: null, code: "" });
    });
  };

  /** Rings turn until they fit, or shake and fall back for someone else. */
  unlock = () =>
    this.play("unlock", "Signal", { refused: false, asking: "" }, async (t, s) => {
      const { guest: participant, visit, data, person } = this.state;
      const work = track(() => this.wallet.unlock({ participant, visit }));
      s.person = data.enrolled ?? person;
      s.guest = participant;
      s.guestVisit = visit;
      await t.at(0);
      this.approach();
      if ((await t.at(BEATS.unlock.decide, work.done)) === "refused") return this.refuse(t, s);
      const B = BEATS.unlock;
      this.lock(TUMBLER.unlock, t.late);
      await t.at(B.identity);
      this.set({ label: "Identity" });
      await t.at(B.key);
      this.set({ label: "Key" });
      await t.at(B.ripple);
      this.ripple();
      await t.at(B.leave);
      this.sync();
      this.code();
      this.resume();
      const { wanted = "wallet" } = this;
      this.wanted = undefined;
      this.go(this.allowed(wanted), { busy: "" }, "replace");
    });

  private async refuse(t: Timeline, s: NohaSignal) {
    const B = BEATS.refuse;
    for (const k of CHANNEL) s.to({ [`k${k}`]: 0.62 + (k % 2) * 0.14 }, 620, "pass", k * 260);
    await t.at(B.identity);
    this.set({ label: "Identity" });
    await t.at(B.shake);
    s.to({ shake: 1 }, 120).to({ line: 0.28 }, 200);
    await t.at(B.release);
    s.to({ shake: 0, k0: 0, k1: 0, k2: 0, k3: 0 }, 900, "out").to({ line: 0.42 }, 700);
    this.set({ busy: "", refused: true });
    await t.at(B.rest);
    s.to({ ga: 0, ringLabels: 1 }, 900);
  }

  /** The logo pill grows into the sidebar while the first deposit arrives. */
  create = () => {
    const limit = parse(this.state.allowance);
    if (!limit) return this.set({ nudge: "Enter a daily limit above 0." });
    return this.play("create", "Creating", { nudge: "" }, async (t) => {
      const B = BEATS.create;
      let before = this.wallet.getState();
      const work = track<"created", void>((reached) =>
        this.wallet.create(limit, (stage) => {
          before = this.wallet.getState();
          reached(stage);
        }),
      );
      await t.at(B.unfold, work.reached("created"));
      this.step = "fund"; // the account exists now, so only the deposit can still fail
      this.set({ data: before });
      this.code();
      this.go("wallet", { label: "Funding" }, "replace");
      await t.at(B.pulse, work.done);
      this.arrive(B.land - B.pulse, () => {});
      await t.at(B.land);
      this.sync({ busy: "" });
    });
  };

  /** Another deposit on Receive, or the first one again after it failed. */
  fund = () => {
    const first = this.state.screen !== "receive";
    return this.play(first ? "create" : "fund", "Funding", { funded: false }, async (t) => {
      const B = BEATS.fund;
      this.step = "fund";
      const receipt = await t.at(B.landed, track(() => this.wallet.fund()).done);
      if (first) return this.arrive(1000, () => this.sync({ busy: "" }));
      this.sync({ busy: "", funded: true, ...this.proof(receipt) });
      this.later(() => this.set({ funded: false }), B.clear - B.landed);
    });
  };

  /** A second reading signs the payment, and a pulse carries it to the ledger. */
  approve = () => {
    const { to, amount: typed, data } = this.state;
    const amount = parse(typed) ?? 0n;
    return this.play("approve", "Reading", {}, async (t, s) => {
      const B = BEATS.send;
      const work = track<"matched" | "alive" | "signed", Receipt>((reached) =>
        this.wallet.send({ to, amount }, reached),
      );
      s.guest = s.person;
      s.guestVisit = data.visit;
      await t.at(0);
      this.approach();
      await t.at(B.decide, work.reached("matched"));
      this.set({ label: "Heartbeat" });
      this.lock(TUMBLER.send, t.late);
      await t.at(B.alive, work.reached("alive"));
      this.ripple();
      this.beat();
      this.set({ label: "Signing" });
      await t.at(B.settling, work.reached("signed"));
      this.set({ label: "Settling" });
      s.set({ out: 0 }).to({ out: 1 }, 1300);
      this.later(() => s.set({ out: 0 }), 2050);
      const receipt = await t.at(B.settled, work.done);
      this.sync();
      this.go("sent", { busy: "", ...this.proof(receipt) });
    });
  };

  renew = () =>
    this.play("renew", "Reading", { menu: "" }, async (t, s) => {
      const B = BEATS.renew;
      const work = track<"matched", Receipt>((reached) => this.wallet.renewHeartbeat(reached));
      s.guest = s.person;
      s.guestVisit = this.state.data.visit;
      await t.at(0);
      this.approach();
      await t.at(B.decide, work.reached("matched"));
      this.lock(TUMBLER.renew, t.late);
      await t.at(B.alive, work.done);
      this.ripple();
      this.beat();
      await t.at(B.rest);
      this.sync({ busy: "" });
    });

  /** The agent signs with its own key, inside its allowance. */
  payAsAgent = () => {
    const { agentAmount, data, busy } = this.state;
    const amount = parse(agentAmount) ?? 0n;
    const { agent, balance } = data;
    if (busy || !agent || agent.spent === null) return;
    const note = !amount
      ? "Enter an amount."
      : amount > this.agentLeft()
        ? "Over today’s allowance. The contract asks for your approval."
        : balance !== null && amount > balance
          ? `You have ${money(balance)} XLM.`
          : "";
    if (note) return this.set({ note, error: null, asking: "" });
    return this.play("agent", "Signing", { note: "", asking: "" }, async (t, s) => {
      const B = BEATS.agent;
      const work = track<"signed", Receipt>((reached) => this.wallet.payAsAgent(amount, reached));
      await t.at(B.settling, work.reached("signed"));
      this.set({ label: "Settling" });
      s.set({ out: 0 }).to({ out: 1 }, 1200);
      this.later(() => s.set({ out: 0 }), 2000);
      const receipt = await t.at(B.settled, work.done);
      this.sync({ busy: "", ...this.proof(receipt) });
      s.to({ arc: share(xlm(this.agentLeft())) }, 700);
    });
  };

  /** Asks first, every time. */
  revoke = () => {
    if (this.state.asking !== "revoke") return this.ask("revoke");
    return this.play("revoke", "Revoking", {}, async (t) => {
      const receipt = await t.at(0, track(() => this.wallet.revokeAgent()).done);
      this.sync({ busy: "", asking: "", ...this.proof(receipt) }, () =>
        this.place("agent", false, MOVES.revoke),
      );
    });
  };

  exportBackup = () =>
    this.play("backup", "Encrypting", {}, async (t) => {
      const backup = await t.at(600, track(() => this.wallet.exportBackup()).done);
      this.set({ busy: "", backup });
    });

  /** Asks first, every time. Then the vault, its key and everything cached here are gone. */
  reset = () => {
    if (this.state.asking !== "reset") return this.ask("reset");
    return this.play("reset", "Erasing", {}, async (t) => {
      await t.at(500, track(() => this.wallet.reset()).done);
      this.close({ allowance: "2.00" });
    });
  };

  signOut = () => {
    if (!this.state.busy) this.wallet.lock(); // changed() sees it and closes the dashboard
  };

  /* ---- Attack Lab: one real attempt at a time --------------------------------------------------------- */

  attack = (...scenarios: Scenario[]) => {
    const { lab, busy } = this.state;
    if (busy) return;
    const queue = [
      ...lab.queue,
      ...scenarios.filter((id) => id !== lab.now && !lab.queue.includes(id)),
    ];
    this.set({ lab: { ...lab, queue, error: null } });
    if (!lab.now) void this.drain();
  };

  attackAll = () => this.attack(...ATTACKS.map(({ id }) => id));

  /** The attempt that runs still finishes: it may already be on its way to a ledger. */
  stopLab = () => this.set({ lab: { ...this.state.lab, queue: [] } });

  private async drain() {
    const { session } = this;
    for (;;) {
      const { lab } = this.state;
      const [now, ...queue] = lab.queue;
      if (!now) return;
      this.set({ lab: { queue, now, told: "", error: null } });
      const least = wait(this.calm ? 60 : BEATS.attack.least);
      let error: Problem | null = null;
      try {
        await Promise.all([this.wallet.attack(now), least]);
      } catch (cause) {
        error = problem(cause);
      }
      // Signing out in the meantime cleared the lab.
      if (!this.alive || this.session !== session) return;
      const { queue: rest } = this.state.lab;
      this.sync({ lab: { queue: error ? [] : rest, now: "", told: error ? "" : now, error } });
      this.resume();
    }
  }

  /* ---- smaller things ------------------------------------------------------------------------------ */

  /** Whose recording to enroll. */
  pick(person: number) {
    this.set({ person, error: null });
    const s = this.signal;
    if (!s) return;
    s.person = person;
    if (!s.running) s.draw();
  }

  /** Whose recording to try at the lock. */
  present(guest: number) {
    const visits = this.wallet.visits(guest);
    const visit = visits.includes(this.state.visit) ? this.state.visit : visits[0];
    this.set({ guest, visit, refused: false, error: null });
  }

  allow(allowance: string) {
    this.set({ allowance, nudge: "", error: null });
    const s = this.signal;
    const arc = share(xlm(parse(allowance) ?? 0n));
    if (s?.running) s.to({ arc }, 180, "out");
    else s?.set({ arc }).draw();
  }

  /** Is the payment complete? If not, what is missing? */
  problem(): string {
    const { amount, to, data } = this.state;
    const { balance, account } = data;
    const value = parse(amount);
    if (!value) return "Enter an amount.";
    if (balance === null) return "Your balance is still loading.";
    if (value > balance) return `You have ${money(balance)} XLM.`;
    if (!to) return "Add a recipient.";
    if (to === account) return "That’s your own address.";
    return isAddress(to) ? "" : "That isn’t a complete Stellar address.";
  }

  review = () => {
    const nudge = this.problem();
    if (nudge) this.set({ nudge });
    else this.go("review");
  };

  copy = async (what: "address" | "code") => {
    const text = what === "code" ? this.state.backup : this.state.data.account;
    if (!text) return;
    let copied: UiState["copied"] = what;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      copied = "failed";
    }
    this.set({ copied });
    clearTimeout(this.copyTimer);
    this.copyTimer = setTimeout(() => {
      if (this.alive) this.set({ copied: "" });
    }, 2400);
  };

  refresh = () => {
    if (this.state.spin) return;
    this.set({ spin: true });
    void this.wallet.refresh();
    this.later(() => this.set({ spin: false }), 950);
  };

  /** Opens a menu. The same press closes it. */
  toggle = (menu: UiState["menu"]) => this.set({ menu: this.state.menu === menu ? "" : menu });

  /** The paper page opens from whatever was pressed, and closes back into it. */
  openPaper = (from: HTMLElement, closed?: () => void) => {
    const { screen, over } = this.state;
    this.origin(from);
    if (isApp(screen)) return this.visit(screen === "transparency" ? "wallet" : "transparency");
    if (over === "open") return this.closePaper();
    this.opener = from;
    this.onClosed = closed;
    this.set({ over: "open" }, () =>
      this.root?.querySelector<HTMLElement>(".close")?.focus({ preventScroll: true }),
    );
  };

  /** Its own address shows it over sign-in too: reading it needs no vault. */
  private paper() {
    const mark = this.rail?.querySelector<HTMLElement>(".net");
    const { screen, over } = this.state;
    if (this.wanted === "transparency" && mark && !isApp(screen) && over !== "open")
      this.openPaper(mark);
  }

  closePaper = () => {
    const { screen, over } = this.state;
    if (over !== "open") return;
    this.set({ over: "shut" }, () => this.opener?.focus({ preventScroll: true }));
    this.later(() => {
      if (this.state.over !== "shut") return;
      this.set({ over: "" });
      this.onClosed?.();
    }, 690);
    if (this.wanted !== "transparency") return;
    this.wanted = undefined;
    this.onScreen?.(screen, true);
  };

  origin(from: Element) {
    const b = this.box(from);
    const z = sizeOf(this.w);
    const app = isApp(this.state.screen);
    if (!b || !this.root) return;
    const dx = app && z === "wide" ? 268 : app && z === "mid" ? 92 : 0;
    const dy = app && z !== "phone" ? 14 : 0;
    this.root.style.setProperty("--dx", `${b.x + Math.min(24, b.w / 2) - dx}px`);
    this.root.style.setProperty("--dy", `${b.y + b.h / 2 - dy}px`);
  }

  /** Judge Mode opens at the step this person is on. */
  judge = () => {
    if (this.state.tour >= 0) return this.set({ tour: -1 });
    const here = TOUR.findIndex(({ screen }) => screen === this.state.screen);
    const next = TOUR.findIndex(({ screen }) => screen === this.entry());
    this.set({
      tour: this.state.screen === "wallet" || here < 0 ? Math.min(next, 3) : here,
      menu: "",
    });
  };

  /** Shows a step, and its screen when this person can already open it. */
  tour = (step: number) => {
    const { screen } = TOUR[step];
    this.set({ tour: step });
    if (!this.state.busy && this.allowed(screen) === screen) this.visit(screen);
  };

  /** Enter in a field presses the one button. */
  press = () => this.button?.click();

  /** Escape closes whatever is open on top. */
  escape = () => {
    const { menu, over, tour, asking, busy } = this.state;
    if (menu) this.set({ menu: "" });
    else if (over === "open") this.closePaper();
    else if (asking && !busy) this.keep();
    else if (tour >= 0) this.set({ tour: -1 });
  };
}
