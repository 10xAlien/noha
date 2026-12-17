import { useState } from "react";
import { Button, Chip, Icon } from "@/components/ui";
import { formatAmount } from "@/lib/amount";
import { useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { useAction, useChallenge, useSubjects } from "./hooks";
import { KitPreview, kitFor, SaveKit } from "./kit";
import { Available, Flow, Notice, Point, ProgressLine, Visual } from "./layout";
import { ReplayOnboarding } from "./replay-onboarding";
import { Preview, Sensors, useSignal } from "./sensors";

const steps = ["Source", "Signal", "Learn", "Recovery", "Account"];
export function Onboarding() {
  const { mode } = useApp();
  if (mode === "replay") return <ReplayOnboarding />;
  return (
    <main aria-label="Authentication">
      <Available>
        <Setup />
      </Available>
    </main>
  );
}

function Setup() {
  const { latest, account, go, startTour, refresh } = useApp();
  const subjects = useSubjects();
  const signal = useSignal();
  const check = useChallenge();
  const [step, setStep] = useState(0);
  const [progress, setProgress] = useState(0);
  const [savedId, setSavedId] = useState<string>();
  const confirmed = !!account && savedId === account.credentialId;
  const { run, error, busy, setError } = useAction();
  const paused = !signal.valid;
  const fs = latest["eeg.frame"]?.fs;
  const beat = latest["chain.heartbeat"];
  const balance = account?.balances.XLM;
  function move(index: number) {
    setError("");
    check.clear();
    setStep(index);
  }
  const back = (
    <Button variant="ghost" disabled={busy} onClick={() => move(step - 1)}>
      Back
    </Button>
  );
  const tour = (
    <Button variant="ghost" icon="play" onClick={startTour}>
      Watch the judge tour
    </Button>
  );
  const common = { step, steps, error, busy };
  if (step === 0)
    return (
      <Flow
        {...common}
        display
        eyebrow="Authentication · Mock setup"
        title="Your mind is the key."
        body="Noha checks your brain signal on this device to unlock a Stellar account. Practice each step with a synthetic signal and a simulated account. No headset is needed."
        stage={{
          label: "Noha",
          meta: "Testnet",
          visual: <Visual />,
          caption: (
            <span className="id-word" lang="ar" dir="rtl">
              نُهى
            </span>
          ),
          note: "Noha · Arabic for mind, intellect",
        }}
        footer={
          <>
            {tour}
            <Button variant="ghost" onClick={() => go("restore")}>
              Restore account
            </Button>
            <Button variant="primary" icon="alt-arrow-right" onClick={() => move(1)}>
              Get started
            </Button>
          </>
        }
      >
        <div className="id-features">
          <Point
            icon="soundwave"
            title="Unlock with your brain signal"
            detail="The local engine checks a short EEG reading."
          />
          <Point
            icon="heart-pulse"
            title="Spending requires presence"
            detail="A recent heartbeat keeps everyday payments available."
          />
          <Point
            icon="shield-keyhole"
            title="Post-quantum signatures"
            detail="The Stellar testnet account verifies ML-DSA signatures."
          />
        </div>
      </Flow>
    );
  if (step === 1)
    return (
      <Flow
        {...common}
        title="Choose a signal source"
        body="Start with the owner’s signal or select a different person to test how Noha refuses a mismatch."
        stage={{
          label: "Signal source",
          meta: fs ? `${fs} Hz` : "Waiting",
          visual: <Preview />,
          caption: "Synthetic EEG",
          note: subjects.source?.subjectId ?? "Loading sources…",
        }}
        footer={
          <>
            {back}
            <Button
              disabled={busy || !subjects.source}
              variant="primary"
              onClick={() =>
                run(async () => {
                  await mock.choose(subjects.source);
                  move(2);
                })
              }
            >
              Continue
            </Button>
          </>
        }
      >
        <div className="id-options">
          {subjects.sources.map(({ subjectId }, i) => (
            <label key={subjectId}>
              <input
                type="radio"
                name="source"
                checked={i === subjects.index}
                onChange={() => subjects.select(i)}
                disabled={busy}
              />
              <Point
                icon={i ? "headphones-round" : "repeat"}
                title={subjectId ?? "Synthetic EEG"}
                detail={
                  i ? "Different person · test a mismatch" : "Account owner · no headset needed"
                }
              />
            </label>
          ))}
          {subjects.failed && <Button onClick={subjects.retry}>Retry</Button>}
        </div>
      </Flow>
    );
  if (step === 2)
    return (
      <Flow
        {...common}
        title="Check the signal"
        body="Each sensor needs good contact before enrollment. Try changing the synthetic signal to test contact loss."
        stage={signal.stage}
        footer={
          <>
            {back}
            <Button
              variant="primary"
              disabled={!signal.valid || busy}
              onClick={() =>
                run(async () => {
                  const result = await mock.start();
                  setProgress(result.progress);
                  move(3);
                })
              }
            >
              Continue
            </Button>
          </>
        }
      >
        <Sensors busy={busy} run={run} />
      </Flow>
    );
  if (step === 3)
    return (
      <Flow
        {...common}
        title="Learn your signal"
        body="Practice enrollment with synthetic EEG. Pause to simulate losing contact. Your progress stays in the mock engine."
        stage={{
          label: "Learning",
          meta: paused ? "Paused" : "Collecting",
          visual: <Visual progress={progress} paused={paused} />,
          caption: paused ? "Signal lost" : "Learning your signal",
          note: paused ? "Restore contact to continue" : "Synthetic EEG",
        }}
        footer={
          <>
            {back}
            {paused ? (
              <Button variant="primary" disabled={busy} onClick={() => run(mock.challenge)}>
                Resume
              </Button>
            ) : (
              <>
                <Button disabled={busy} onClick={() => run(mock.remove)}>
                  Pause
                </Button>
                <Button
                  disabled={busy}
                  variant="primary"
                  onClick={() =>
                    run(async () => {
                      const result = await mock.finish();
                      if (result.state !== "enrolled")
                        throw Error("Enrollment is still in progress.");
                      setProgress(result.progress);
                      setSavedId(undefined);
                      move(4);
                    })
                  }
                >
                  Finish learning
                </Button>
              </>
            )}
          </>
        }
      >
        <div className="id-lines">
          <ProgressLine
            done
            title="Choose a signal"
            detail={subjects.source?.subjectId ?? "Synthetic EEG"}
          />
          <ProgressLine done title="Check the sensors" detail="Initial contact verified" />
          <ProgressLine
            title="Collect a sample"
            detail={paused ? "Restore contact to continue" : "Mock enrollment"}
            current={progress}
            value={paused ? "Paused" : `${Math.round(progress * 100)}%`}
          />
          <ProgressLine title="Finish learning" detail="Confirm the enrollment" />
        </div>
      </Flow>
    );
  if (step === 4)
    return (
      <Flow
        {...common}
        title="Save your recovery kit"
        body="This download lets you practice account recovery. It contains mock identifiers only."
        stage={{
          label: "Recovery kit",
          meta: "Mock",
          visual: <KitPreview kit={account && kitFor(account)} />,
          caption: "Your kit stays local",
          note: "No brain signal or key material included",
        }}
        footer={
          <>
            <Button variant="ghost" onClick={() => move(2)}>
              Back
            </Button>
            <Button variant="primary" disabled={!confirmed || !account} onClick={() => move(5)}>
              Continue
            </Button>
          </>
        }
      >
        {account ? (
          <SaveKit
            account={account}
            checked={confirmed}
            confirm={(ok) => setSavedId(ok ? account.credentialId : undefined)}
          />
        ) : (
          <Button onClick={refresh}>Reload account</Button>
        )}
      </Flow>
    );
  if (!check.verified)
    return (
      <Flow
        {...common}
        title="Set up your account"
        body="Review the mock account and its spending rules. A simulated blink check starts your first presence window."
        stage={{
          label: "Your account",
          meta: "Stellar testnet",
          visual: (
            <div className="id-wallet">
              <div>
                <span className="id-mark" />
                <Chip icon="atom">ML-DSA</Chip>
              </div>
              <p>
                Smart account<strong>{account?.address ?? "Mock account"}</strong>
              </p>
              <div>
                <p>
                  Balance<small>{balance ? `${formatAmount(balance)} XLM` : "Unavailable"}</small>
                </p>
                <Chip icon="heart-pulse">Presence required</Chip>
              </div>
            </div>
          ),
          caption: "Mock smart account",
          note: "Local rehearsal · no deployment",
        }}
        footer={
          <>
            {back}
            {check.failed ? (
              <Button variant="primary" onClick={() => move(1)}>
                Try again
              </Button>
            ) : (
              <Button
                variant="primary"
                disabled={busy || !!check.prompt || !account}
                onClick={() => run(check.start)}
              >
                {check.prompt ? "Checking…" : "Check presence"}
              </Button>
            )}
          </>
        }
      >
        <div className="id-lines">
          <ProgressLine done={!!account} title="Load the account" detail="Mock smart account" />
          <ProgressLine
            done={!!account?.signers.length}
            title="Review the signer"
            detail={account?.signers.join(", ") ?? "Unavailable"}
          />
          <ProgressLine
            done={!!account}
            title="Daily limit"
            detail={account ? `${account.dailyCap} XLM per day` : "Unavailable"}
          />
          <ProgressLine
            title="First presence heartbeat"
            detail="Simulated blink challenge"
            current={check.prompt ? 0.5 : 0}
            value={check.failed ? "Failed" : undefined}
          />
          {check.failed && <Notice error>Presence check failed. Try the owner’s signal.</Notice>}
        </div>
      </Flow>
    );
  return (
    <Flow
      {...common}
      step={steps.length + 1}
      eyebrow="All set"
      title="You’re in."
      display
      body="The mock account is ready. Explore how presence affects payments and test the checks that guard your account."
      stage={{
        label: "Present",
        meta: beat ? `Window ${beat.windowSeconds} s` : "Mock",
        visual: <Visual complete />,
        caption: "You’re present",
        note: "Simulated blink verified",
      }}
      footer={
        <>
          {tour}
          <Button variant="primary" onClick={() => go("console")}>
            Open the console
          </Button>
        </>
      }
    >
      <div className="id-options">
        <p>Try this first</p>
        <button type="button" onClick={() => go("send")}>
          <Point icon="plain-3" title="Send a payment" detail="Review a simulated payment" />
          <Icon name="alt-arrow-right" />
        </button>
        <button
          type="button"
          onClick={() =>
            run(async () => {
              await mock.remove();
              go("console");
            })
          }
        >
          <Point
            icon="headphones-round"
            title="Take the headset off"
            detail="Watch spending stop"
          />
          <Icon name="alt-arrow-right" />
        </button>
        <button type="button" onClick={() => go("attacks")}>
          <Point icon="test-tube" title="Try to break it" detail="Open the Attack Lab" />
          <Icon name="alt-arrow-right" />
        </button>
      </div>
    </Flow>
  );
}
