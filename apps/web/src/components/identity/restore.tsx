import { useState } from "react";
import { Button, Icon, useClock } from "@/components/ui";
import { useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { useAction, useChallenge, useSubjects } from "./hooks";
import { code, date, filename, KitInput, KitPreview, kitFor, readKit } from "./kit";
import { Available, Detail, Flow, Path, Point, Visual } from "./layout";
import { Preview, Sensors, useSignal } from "./sensors";

const steps = ["Kit", "Unlock", "Signal", "You"];
export function Restore() {
  return (
    <Available>
      <RestoreKit />
    </Available>
  );
}

function RestoreKit() {
  const { account, go } = useApp();
  const { valid, stage } = useSignal();
  const { error, busy, run, setError } = useAction();
  const subjects = useSubjects();
  const check = useChallenge();
  const now = useClock();
  const [kit, load] = useState<Awaited<ReturnType<typeof readKit>>>();
  const [input, setInput] = useState("");
  const [step, move] = useState(1);
  function back() {
    setError("");
    check.clear();
    if (step === 1) go("onboarding");
    else move(step - 1);
    setInput("");
    if (step === 2) load(undefined);
  }
  const common = { step, steps, busy, error };
  const cancel = (
    <Button variant="ghost" disabled={busy} onClick={back}>
      {step === 4 && !check.failed ? "Cancel" : "Back"}
    </Button>
  );
  if (!kit)
    return (
      <Flow
        {...common}
        title="Restore your account"
        eyebrow="Restore · step 1 of 4"
        body="Choose a mock recovery kit saved during setup, then confirm the demo code and check the synthetic signal."
        stage={{
          label: "Recovery kit",
          meta: "Not loaded",
          visual: <KitPreview />,
          caption: "Your kit, then your mind",
          note: "The kit alone cannot unlock the account",
        }}
        footer={
          <>
            {cancel}
            <Button
              variant="primary"
              disabled={!account || busy}
              onClick={() => {
                if (account) {
                  setError("");
                  load(kitFor(account));
                  move(2);
                }
              }}
            >
              Use sample kit
            </Button>
          </>
        }
      >
        <KitInput
          load={(file) =>
            run(async () => {
              const result = await readKit(file);
              load(result);
              move(2);
            })
          }
        />
      </Flow>
    );
  if (step === 2)
    return (
      <Flow
        {...common}
        title="Unlock your kit"
        body={`Use the public demo code ${code}. No password is needed.`}
        stage={{
          label: "Recovery kit",
          meta: error ? "Still locked" : "Mock",
          visual: <KitPreview kit={kit} />,
          caption: "Kit loaded",
          note: `Issued ${date(kit.issuedAt)}`,
        }}
        footer={
          <>
            {cancel}
            <Button variant="primary" form="kit-form" type="submit" disabled={!input}>
              Unlock kit
            </Button>
          </>
        }
      >
        <form
          id="kit-form"
          className="id-save"
          onSubmit={(e) => {
            e.preventDefault();
            if (input !== code) {
              setError("That code doesn’t open this kit.");
              return;
            }
            setError("");
            setInput("");
            move(3);
          }}
        >
          <Point icon="shield-keyhole" title={filename} detail={kit.credentialId}>
            <Button aria-label="Remove kit" onClick={back}>
              <Icon name="close" />
            </Button>
          </Point>
          <label className="id-code">
            Demo code
            <input
              autoComplete="off"
              value={input}
              maxLength={code.length}
              aria-invalid={!!error}
              onChange={(e) => {
                setInput(e.target.value);
                setError("");
              }}
            />
          </label>
        </form>
      </Flow>
    );
  if (step === 3)
    return (
      <Flow
        {...common}
        title="Check the headset signal"
        body="Choose the synthetic signal to check against the account."
        stage={stage}
        footer={
          <>
            {cancel}
            {subjects.failed ? (
              <Button onClick={subjects.retry}>Retry</Button>
            ) : (
              <select
                aria-label="Mock signal"
                value={subjects.index}
                disabled={busy}
                onChange={(e) => subjects.select(Number(e.target.value))}
              >
                {subjects.sources.map(({ subjectId }, i) => (
                  <option key={subjectId} value={i}>
                    {subjectId}
                  </option>
                ))}
              </select>
            )}
            <Button
              variant="primary"
              disabled={busy || !valid || !subjects.source}
              onClick={() =>
                run(async () => {
                  await mock.choose(subjects.source);
                  await check.start();
                  move(4);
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
  if (check.verified)
    return (
      <Flow
        {...common}
        step={steps.length + 1}
        eyebrow="Restored"
        title="Account restored"
        body="The mock engine accepted the owner’s signal. The simulated account is unlocked for this session."
        stage={{
          label: "Restored",
          meta: date(now),
          visual: <Visual complete />,
          caption: "It’s you",
          note: "Simulated check passed",
        }}
        footer={
          <Button variant="primary" onClick={() => go("console")}>
            Open Neural Console
          </Button>
        }
      >
        <div>
          <Detail label="Account">Mock account</Detail>
          <Detail label="Signer">{account?.signers.join(", ")}</Detail>
          <Detail label="Credential">{account?.credentialId}</Detail>
          <Detail label="Presence">Unlocked</Detail>
        </div>
      </Flow>
    );
  const prompt = check.prompt;
  const remaining = prompt
    ? `${Math.max(0, Math.floor((prompt.deadline - now) / 1000))} s`
    : "Waiting";
  const failed = check.failed;
  return (
    <Flow
      {...common}
      title={failed ? "We couldn’t verify it’s you" : "Prove it’s you"}
      body={
        failed
          ? "The mock engine refused this signal. Check contact and select the owner’s signal to try again."
          : "Hold still for a moment. The mock engine simulates the blink response and checks the selected signal."
      }
      stage={{
        label: "Checking",
        meta: failed ? "No match" : remaining,
        visual: <Visual />,
        caption: failed ? "Not verified" : "Blink on cue",
        note: failed ? "Your file stays on this device" : "Simulated blink challenge",
      }}
      footer={
        <>
          {cancel}
          {failed && (
            <Button variant="primary" onClick={back}>
              Try again
            </Button>
          )}
        </>
      }
    >
      <div className="id-verification">
        <Path names="restore" current={failed ? 1 : 2} />
        {!failed && (
          <div>
            <p>Frontal signal · AF7 + AF8</p>
            <Preview frontal />
            <Detail label="Pattern">{prompt?.pattern.join(" · ")}</Detail>
          </div>
        )}
      </div>
    </Flow>
  );
}
