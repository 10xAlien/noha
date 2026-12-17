"use client";
import type { Account, AgentRequest } from "@noha/protocol";
import { useCallback, useEffect, useState } from "react";
import { ApproveModal } from "@/components/ApproveModal";
import { AttackLab } from "@/components/AttackLab";
import { Onboarding, Restore, Security } from "@/components/identity";
import { JudgeMode } from "@/components/JudgeMode";
import { NeuralConsole } from "@/components/NeuralConsole";
import { PresencePanel, PresencePill } from "@/components/Presence";
import { Transparency } from "@/components/Transparency";
import { Button, Dialog, GlassPanel, Icon, Logo, Mindprint, ModeChip } from "@/components/ui";
import { ActivityHistory, Agents, Wallet } from "@/components/wallet";
import { Send } from "@/components/wallet/Send";
import { AppContext, nav, type Payment, type View } from "@/lib/app";
import { mock, useEngine } from "@/lib/engine";
import "@/styles/console.css";

const screens: Partial<Record<View, () => React.ReactNode>> = {
  console: NeuralConsole,
  attacks: AttackLab,
  transparency: Transparency,
  onboarding: Onboarding,
  restore: Restore,
  security: Security,
  wallet: Wallet,
  history: ActivityHistory,
  send: Send,
  agents: Agents,
};
const main: View[] = ["console", "wallet", "attacks", "security", "agents", "transparency"];
const tabs = ["Console", "Wallet", "Attacks", "Security"];
function locationView(): View {
  const view = new URLSearchParams(location.search).get("view");
  return view && Object.hasOwn(nav, view) ? (view as View) : "console";
}

export default function Home() {
  const [retry, setRetry] = useState(0);
  const engine = useEngine(retry);
  const { latest, connection } = engine;
  const mode = latest["system.mode"]?.mode;
  const [view, setView] = useState<View>("console");
  const [tour, setTour] = useState(0);
  const [overlay, setOverlay] = useState<"more" | "presence" | null>(null);
  const [payment, setPayment] = useState<Payment>();
  const [notice, toast] = useState("");
  const [version, update] = useState(0);
  const [account, setAccount] = useState<Account>();
  const [request, setRequest] = useState<AgentRequest>();
  const [failed, setFailed] = useState(false);
  const refresh = useCallback(() => update((n) => n + 1), []);
  const unlock = useCallback(() => setOverlay("presence"), []);
  const navigate = useCallback((next: View) => {
    setView(next);
    setOverlay(null);
    setTour(0);
    setPayment(undefined);
    window.scrollTo(0, 0);
  }, []);
  const go = useCallback(
    (next: View) => {
      history.pushState(null, "", next === "console" ? "/" : `/?view=${next}`);
      navigate(next);
    },
    [navigate],
  );
  useEffect(() => {
    function change() {
      navigate(locationView());
    }
    change();
    addEventListener("popstate", change);
    return () => removeEventListener("popstate", change);
  }, [navigate]);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => toast(""), 6000);
    return () => clearTimeout(id);
  }, [notice]);
  const source = latest["system.mode"];
  const tx = latest["chain.tx"];
  // biome-ignore lint/correctness/useExhaustiveDependencies: edits and transaction events invalidate the wallet snapshot.
  useEffect(() => {
    if (source?.mode !== "mock") {
      setAccount(undefined);
      setRequest(undefined);
      setPayment(undefined);
      setOverlay(null);
      return;
    }
    let cancelled = false;
    setFailed(false);
    Promise.all([mock.account(), mock.requests()])
      .then(([wallet, pending]) => {
        if (!cancelled) {
          setAccount(wallet);
          setRequest(pending.requests[0]);
        }
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [source, version, tx]);
  const state = latest["presence.state"];
  const alert = latest["alertness.state"]?.state;
  const present = mode === "mock" && state?.state === "PRESENT" && alert === "awake";
  useEffect(() => {
    if (state?.reason === "headset_off") toast("Locked · Headset removed");
  }, [state]);
  const tone =
    state?.state === "LOCKED"
      ? "locked"
      : state?.state === "DEGRADED" || state?.state === "CHALLENGE"
        ? "challenge"
        : present
          ? "present"
          : "neutral";
  const screen: View =
    tour === 7
      ? "attacks"
      : tour === 10
        ? "agents"
        : tour === 11
          ? "transparency"
          : tour
            ? "console"
            : view;
  const Screen = screens[screen];
  const active = screen === "history" || screen === "send" ? "wallet" : screen;
  const full = screen === "onboarding" || screen === "restore";
  const startTour = () => {
    go("console");
    setTour(1);
  };
  const links = main.map((key, i) => (
    <button
      type="button"
      key={key}
      aria-current={key === active ? "page" : undefined}
      onClick={() => go(key)}
    >
      <Icon name={nav[key][1]} />
      <span>{nav[key][0]}</span>
      <span className="tab-title">{tabs[i]}</span>
    </button>
  ));
  const judge = (
    <Button icon="play" className="judge-start" onClick={startTour}>
      Judge mode
    </Button>
  );
  const body = !mode ? (
    <GlassPanel className="empty-engine">
      <Mindprint still>
        <Icon name="close" />
      </Mindprint>
      <h3>{connection === "connecting" ? "Connecting…" : "Neural engine offline"}</h3>
      <p className="sub">
        Start <code>make demo</code> or <code>make dev</code>, then retry.
      </p>
      <Button icon="restart" onClick={() => setRetry((n) => n + 1)}>
        Retry
      </Button>
    </GlassPanel>
  ) : failed ? (
    <GlassPanel>
      Wallet unavailable. <Button onClick={refresh}>Retry</Button>
    </GlassPanel>
  ) : Screen ? (
    <Screen key={mode} />
  ) : null;
  return (
    <AppContext.Provider
      value={{
        ...engine,
        mode,
        account,
        request,
        present,
        go,
        toast,
        refresh,
        unlock,
        approve: setPayment,
        tour,
        startTour,
      }}
    >
      <div className={`workspace light-${tone}`} data-screen={screen} data-tour={tour}>
        {full && mode ? (
          body
        ) : (
          <div className="shell">
            <GlassPanel className="rail">
              <Logo />
              <nav aria-label="Main">{links}</nav>
              {judge}
              <a href="/site" className="mono-note">
                noha.network · v0 demo
              </a>
            </GlassPanel>
            <main className="content">
              <header className="topbar">
                <div>
                  <h1>{nav[screen][0]}</h1>
                  <p>{nav[screen][2]}</p>
                </div>
                <Logo />
                <ModeChip />
                <PresencePill />
              </header>
              {body}
            </main>
            <nav className="tabbar" aria-label="Mobile">
              {links.slice(0, 4)}
              <button type="button" onClick={() => setOverlay("more")}>
                <Icon name="hamburger-menu" />
                More
              </button>
            </nav>
          </div>
        )}
        {overlay === "more" && (
          <Dialog label="More" onClose={() => setOverlay(null)}>
            <nav className="extra-nav">
              {links.slice(4)}
              {judge}
            </nav>
            <Button onClick={() => setOverlay(null)}>Close</Button>
          </Dialog>
        )}
        {overlay === "presence" && mode === "mock" && (
          <PresencePanel close={() => setOverlay(null)} />
        )}
        {payment && mode === "mock" && (
          <ApproveModal payment={payment} close={() => setPayment(undefined)} />
        )}
        {tour > 0 && <JudgeMode step={tour} setStep={setTour} />}
        {notice && !tour && (
          <GlassPanel className="notice spread" role="status">
            <Icon name="info-circle" />
            {notice}
            <button type="button" aria-label="Dismiss" onClick={() => toast("")}>
              <Icon name="close" />
            </button>
          </GlassPanel>
        )}
      </div>
    </AppContext.Provider>
  );
}
