"use client";
import type { Account, AgentRequest } from "@noha/protocol";
import { useCallback, useEffect, useState } from "react";
import { ApproveModal } from "@/components/ApproveModal";
import { AttackLab } from "@/components/AttackLab";
import { CrossDayApproval, CrossDayPanel } from "@/components/CrossDay";
import { Onboarding, Restore, Security } from "@/components/identity";
import { JudgeMode } from "@/components/JudgeMode";
import { NeuralConsole } from "@/components/NeuralConsole";
import { PresencePanel, PresencePill } from "@/components/Presence";
import { Stellar } from "@/components/Stellar";
import { Transparency } from "@/components/Transparency";
import {
  Button,
  Dialog,
  GlassPanel,
  Icon,
  Logo,
  Mindprint,
  ModeChip,
  useClock,
} from "@/components/ui";
import { ActivityHistory, Agents, Wallet } from "@/components/wallet";
import { Send } from "@/components/wallet/Send";
import { AppContext, nav, type Payment, type View } from "@/lib/app";
import { useTestnetChecks } from "@/lib/attacks";
import { mock, useEngine } from "@/lib/engine";
import { museSource } from "@/lib/muse";
import { type VaultSnapshot, vaultApi } from "@/lib/vault";
import "@/styles/console.css";

const screens: Partial<Record<View, () => React.ReactNode>> = {
  console: NeuralConsole,
  testnet: Stellar,
  attacks: AttackLab,
  transparency: Transparency,
  authentication: Onboarding,
  onboarding: Onboarding,
  restore: Restore,
  security: Security,
  wallet: Wallet,
  history: ActivityHistory,
  send: Send,
  agents: Agents,
};
const main: View[] = [
  "console",
  "authentication",
  "wallet",
  "security",
  "attacks",
  "agents",
  "transparency",
];
const replaySubtitles: Partial<Record<View, string>> = {
  console: "Enroll on day one. Unlock and sign on a later visit.",
  wallet: "Your local balance, signed activity and spending limit.",
  send: "Sign a local XLM instruction with a return recording.",
  agents: "Review local agent requests against the spending limit.",
  history: "Verified instructions and local wallet activity.",
  security: "Your EEG vault, passkey and encrypted backup.",
};
const museSubtitles: Partial<Record<View, string>> = {
  ...replaySubtitles,
  attacks: "Run local checks or inspect archived evidence.",
};
const tabs = ["Console", "Auth", "Wallet", "Security"];
function locationView(): View {
  const view = new URLSearchParams(location.search).get("view");
  return view && Object.hasOwn(nav, view) ? (view as View) : "console";
}

export default function Home() {
  const [retry, setRetry] = useState(0);
  const engine = useEngine(retry);
  const lab = useTestnetChecks();
  const { latest, connection } = engine;
  const mode = latest["system.mode"]?.mode;
  const [view, setView] = useState<View>("console");
  const [tour, setTour] = useState(0);
  const [pausedStep, pauseTour] = useState(0);
  const [overlay, setOverlay] = useState<"more" | "presence" | null>(null);
  const [payment, setPayment] = useState<Payment>();
  const [notice, toast] = useState("");
  const [version, update] = useState(0);
  const [mockAccount, setAccount] = useState<Account>();
  const [mockRequest, setRequest] = useState<AgentRequest>();
  const [vault, setVault] = useState<VaultSnapshot>();
  const now = useClock();
  const account = mode === "replay" ? (vault?.account ?? undefined) : mockAccount;
  const request = mode === "replay" ? (vault?.request ?? undefined) : mockRequest;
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
  const revision = latest["vault.state"]?.revision;
  // biome-ignore lint/correctness/useExhaustiveDependencies: a new transport ends every in-flight review.
  useEffect(() => {
    setVault(undefined);
    setFailed(false);
    setOverlay(null);
    setPayment(undefined);
    setTour(0);
    pauseTour(0);
  }, [source]);
  // biome-ignore lint/correctness/useExhaustiveDependencies: WebSocket notices and explicit retry refresh the engine snapshot.
  useEffect(() => {
    if (source?.mode !== "replay") return;
    let active = true;
    vaultApi
      .state()
      .then((data) => {
        if (!active) return;
        setVault(data);
        setFailed(false);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, [source, revision, version]);
  // biome-ignore lint/correctness/useExhaustiveDependencies: edits and transaction events invalidate the wallet snapshot.
  useEffect(() => {
    if (source?.mode !== "mock") {
      setAccount(undefined);
      setRequest(undefined);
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
  const present =
    mode === "replay"
      ? (vault?.unlockedUntil ?? 0) > now && (!alert || alert === "awake")
      : mode === "mock" && state?.state === "PRESENT" && alert === "awake";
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
  const routedVault = mode === "replay" && screen === "restore";
  const Screen = routedVault ? NeuralConsole : screens[screen];
  const active = screen === "history" || screen === "send" ? "wallet" : screen;
  const full =
    !routedVault &&
    (screen === "authentication" || screen === "onboarding" || screen === "restore");
  const startTour = () => {
    go("console");
    setTour(pausedStep || 1);
    pauseTour(0);
  };
  const routes: View[] = vault?.testnet ? [...main, "testnet"] : main;
  const study = museSource(vault?.museProfile);
  const subtitles: Partial<Record<View, string>> = vault?.muse
    ? {
        ...museSubtitles,
        console: `${study.label} ${vault.museProfile ?? "replay"} · ${vault.testnet ? "Local signing and Stellar testnet" : "Local signatures only"}`,
        security: `Your ${study.headset} EEG vault and encrypted local backup.`,
        send: `Sign a local XLM instruction with a separate ${study.headset} recording.`,
      }
    : replaySubtitles;
  const fallback = mode === "mock" && source?.labels.find((label) => /fallback/i.test(label));
  const links = routes.map((key, i) => (
    <button
      type="button"
      key={key}
      aria-label={key === "authentication" ? nav[key][0] : undefined}
      aria-current={key === active ? "page" : undefined}
      onClick={() => go(key)}
    >
      <Icon name={nav[key][1]} />
      <span>{nav[key][0]}</span>
      <span className="tab-title">{tabs[i]}</span>
    </button>
  ));
  const judge = (
    <Button
      icon="play"
      className="judge-start"
      disabled={!mode || (mode === "replay" && !vault)}
      onClick={startTour}
    >
      {pausedStep ? `Resume tour · ${pausedStep}/11` : "Judge mode"}
    </Button>
  );
  const body = !mode ? (
    <GlassPanel className="empty-engine">
      <Mindprint quiet>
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
      Wallet unavailable. For a paired wallet, open the private link from the launcher.{" "}
      <Button onClick={refresh}>Retry</Button>
    </GlassPanel>
  ) : Screen ? (
    <Screen key={mode} />
  ) : null;
  return (
    <AppContext.Provider
      value={{
        ...engine,
        mode,
        lab,
        account,
        vault,
        setVault,
        request,
        present,
        go,
        toast,
        refresh,
        unlock,
        approve: setPayment,
        tour,
        startTour,
        pausedStep,
        pauseTour,
      }}
    >
      <div className={`workspace light-${tone}`} data-screen={screen} data-tour={tour}>
        {full && mode && !failed ? (
          body
        ) : (
          <div className="shell">
            <GlassPanel className="rail">
              <Logo />
              <nav aria-label="Main">{links}</nav>
              {judge}
              <a href="/site" className="mono-note">
                Noha · Demo
              </a>
            </GlassPanel>
            <main className="content">
              <header className="topbar sticky-mode-header">
                <div>
                  <h1>{nav[routedVault ? "console" : screen][0]}</h1>
                  <p>
                    {screen === "attacks" && vault?.testnet
                      ? "Check a disposable Stellar testnet account. Your wallet stays separate."
                      : mode === "replay"
                        ? (subtitles[routedVault ? "console" : screen] ?? nav[screen][2])
                        : nav[screen][2]}
                  </p>
                </div>
                <Logo />
                <ModeChip
                  testnet={(screen === "testnet" || screen === "attacks") && !!vault?.testnet}
                />
                <PresencePill />
              </header>
              {fallback && screen === "console" && (
                <p role="status" className="fallback-banner">
                  <Icon name="info-circle" />
                  {fallback} Synthetic EEG and simulated transfers only.
                </p>
              )}
              {body}
            </main>
            <nav className="tabbar" aria-label="Mobile">
              {links.slice(0, tabs.length)}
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
              {links.slice(tabs.length)}
              {judge}
            </nav>
            <Button onClick={() => setOverlay(null)}>Close</Button>
          </Dialog>
        )}
        {overlay === "presence" && mode === "mock" && (
          <PresencePanel close={() => setOverlay(null)} />
        )}
        {mode === "replay" && !failed && (routedVault || overlay === "presence") && (
          <CrossDayPanel
            returnToAgent={screen === "agents"}
            returnToTestnet={screen === "testnet"}
            key={screen}
            initial={screen === "restore" ? "restore" : undefined}
            close={() => (routedVault ? go("console") : setOverlay(null))}
          />
        )}
        {payment && mode === "replay" && (
          <CrossDayApproval payment={payment} close={() => setPayment(undefined)} />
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
