"use client";
import { type KeyboardEvent, memo, useEffect, useRef, useState } from "react";
import { DefensePath, HeartbeatPulse, SignatureMatrix, Traces } from "./charts";
import { Hero3D } from "./Hero3D";
import { Icon, Logo, Start } from "./kit";

const chapters = [
  {
    at: 0,
    name: "Faces can be faked",
    lines: [
      "Imagine a wallet that asks for a fresh signal before it spends.",
      "Noha pairs an EEG reading with a new blink cue.",
      "The demo uses public recordings and simulated blinks.",
    ],
  },
  {
    at: 18,
    name: "Keys can be broken",
    lines: [
      "A separate Stellar key pays the network fee.",
      "The account still needs a signature from its own key.",
      "Noha uses ML-DSA-44 to sign each request.",
    ],
  },
  {
    at: 36,
    name: "Your mind is the key",
    lines: [
      "A headband picks up small changes in voltage.",
      "Four channels capture a pattern across time.",
      "Noha compares a new reading with the enrolled pattern.",
      "A matching reading opens one more check, a blink challenge.",
    ],
  },
  {
    at: 62,
    name: "Present to pay",
    lines: [
      "A signed heartbeat starts a 90-second window.",
      "A signed transfer must fit within that window and the spending cap.",
      "In the mock session, removing the headset locks approval.",
      "Without a fresh heartbeat, the spending window expires.",
    ],
  },
  {
    at: 88,
    name: "Try to break it",
    lines: [
      "The Attack Lab traces each test to the check it exercises.",
      "A different participant’s recording failed the local match.",
      "A damaged signature failed on Stellar testnet.",
      "The account also refused a transfer 100 seconds after a heartbeat.",
      "Explore the checks and the recorded results in Noha.",
    ],
  },
];
const length = 120;
const clock = (time: number) =>
  `${Math.floor(time / 60)}:${String(Math.floor(time % 60)).padStart(2, "0")}`;

const Scene = memo(function Scene({
  chapterIndex,
  active,
}: {
  chapterIndex: number;
  active: boolean;
}) {
  switch (chapterIndex) {
    case 0:
      return <Hero3D />;
    case 1:
      return <SignatureMatrix />;
    case 2:
      return <Traces />;
    case 3:
      return <HeartbeatPulse active={active} />;
    default:
      return <DefensePath />;
  }
});

export function Story() {
  const player = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [captions, setCaptions] = useState(true);
  const [hidden, setHidden] = useState(false);
  const lastInput = useRef(0);
  const elapsed = useRef(0);
  const ended = time >= length;
  const chapterIndex = chapters.findLastIndex((c) => c.at <= time);
  const chapter = chapters[chapterIndex];
  const next = chapters[chapterIndex + 1]?.at ?? length;
  const line = Math.floor((chapter.lines.length * (time - chapter.at)) / (next - chapter.at));
  const poster = time === 0 && !playing;

  function reveal() {
    setHidden(false);
    lastInput.current = performance.now();
  }
  function seek(target: number) {
    elapsed.current = Math.min(length, Math.max(0, target));
    setTime(elapsed.current);
    if (elapsed.current === length) setPlaying(false);
    reveal();
  }
  function toggle() {
    if (ended) seek(0);
    setPlaying(!playing);
    reveal();
  }
  function full() {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void player.current?.requestFullscreen?.().catch(() => {});
  }
  function caption() {
    setCaptions(!captions);
    try {
      localStorage.setItem("noha-captions", String(!captions));
    } catch {
      /* Keep captions in memory when storage is disabled. */
    }
  }
  function key(e: KeyboardEvent) {
    reveal();
    switch (e.key.toLowerCase()) {
      case " ":
        if ((e.target as Element).closest("button,a")) return;
        toggle();
        break;
      case "k":
        toggle();
        break;
      case "arrowleft":
        seek(time - 5);
        break;
      case "arrowright":
        seek(time + 5);
        break;
      case "j":
        seek(time - 10);
        break;
      case "l":
        seek(time + 10);
        break;
      case "home":
        seek(0);
        break;
      case "end":
        seek(length);
        break;
      case "f":
        full();
        break;
      case "c":
        caption();
        break;
      default:
        return;
    }
    e.preventDefault();
  }
  useEffect(() => {
    if (!playing) return;
    // A chapter or play button disappears on activation. Keep keyboard shortcuts in the dialog.
    const dialog = player.current;
    if (dialog && !dialog.contains(document.activeElement)) dialog.focus();
    let previous = performance.now();
    const timer = setInterval(() => {
      const now = performance.now();
      elapsed.current = Math.min(length, elapsed.current + (now - previous) / 1000);
      previous = now;
      setTime(elapsed.current);
      if (elapsed.current >= length) setPlaying(false);
      if (now - lastInput.current > 2500 && !matchMedia("(prefers-reduced-motion: reduce)").matches)
        setHidden(true);
    }, 125);
    return () => clearInterval(timer);
  }, [playing]);
  function show() {
    try {
      setCaptions(localStorage.getItem("noha-captions") !== "false");
    } catch {
      /* Keep the accessible default. */
    }
    setOpen(true);
    player.current?.showModal();
  }
  return (
    <>
      <button type="button" className="site-video" onClick={show}>
        <span className="site-orb">
          <Icon name="play" />
        </span>
        Play video <small>2 min</small>
      </button>
      <dialog
        aria-label="The story"
        className="site-story"
        ref={player}
        onKeyDown={key}
        onPointerMove={reveal}
        onClose={() => {
          seek(0);
          setPlaying(false);
          setOpen(false);
        }}
      >
        {open && (
          <>
            <div className="site-between">
              <span>
                The story{" "}
                <small>
                  {poster || ended
                    ? "2 min · silent film"
                    : `Chapter ${chapterIndex + 1} of 5 · ${chapter.name}`}
                </small>
              </span>
              <button
                type="button"
                aria-label="Close video"
                className="site-orb"
                onClick={() => player.current?.close()}
              >
                <Icon name="close" />
              </button>
            </div>
            <div className="site-stage" data-playing={playing} data-ended={ended}>
              <div className="site-scene" aria-hidden="true" inert>
                {poster || ended ? (
                  <Hero3D />
                ) : (
                  <div key={chapter.name} className="site-chapter">
                    <Scene chapterIndex={chapterIndex} active={time < 79} />
                  </div>
                )}
              </div>
              {poster && (
                <div className="site-story-title">
                  <small>01 – 05 · Two minutes</small>
                  <h3>Why your mind is the key</h3>
                </div>
              )}
              {ended ? (
                <div className="site-stack">
                  <Logo />
                  <h2>Your mind is the key.</h2>
                  <div className="site-actions">
                    <button className="site-button ui-button" type="button" onClick={toggle}>
                      <Icon name="restart" />
                      Watch again
                    </button>
                    <Start />
                  </div>
                  <small>Stellar testnet</small>
                </div>
              ) : (
                !playing && (
                  <button
                    type="button"
                    className="site-play"
                    onClick={toggle}
                    aria-label={poster ? "Play" : "Resume"}
                  >
                    <Icon name="play" />
                  </button>
                )
              )}
              {playing && captions && <p className="site-subtitles">{chapter.lines[line]}</p>}
              {!playing && !poster && !ended && (
                <div className="site-chapters">
                  <small>Chapters</small>
                  {chapters.map((c, i) => (
                    <button
                      type="button"
                      key={c.at}
                      aria-current={i === chapterIndex ? "step" : undefined}
                      onClick={() => {
                        seek(c.at);
                        setPlaying(true);
                      }}
                    >
                      <small>0{i + 1}</small>
                      {c.name} <small>{clock(c.at)}</small>
                    </button>
                  ))}
                </div>
              )}
              {!poster && (
                <div className="site-timeline" data-hidden={playing && hidden}>
                  <button type="button" aria-label={playing ? "Pause" : "Play"} onClick={toggle}>
                    <Icon name={playing ? "pause" : "play"} />
                  </button>
                  <small>{clock(time)} / 2:00</small>
                  <div className="site-track">
                    {chapters.slice(1).map(({ at }) => (
                      <i aria-hidden="true" style={{ left: `${(100 * at) / length}%` }} key={at} />
                    ))}
                    <input
                      aria-label="Seek"
                      type="range"
                      min={0}
                      max={length}
                      value={Math.floor(time)}
                      title={`${chapter.name} · ${clock(time)}`}
                      aria-valuetext={`${clock(time)} of 2:00, ${chapter.name}`}
                      onChange={(e) => seek(Number(e.target.value))}
                    />
                  </div>
                  <button
                    type="button"
                    aria-label="Captions"
                    aria-pressed={captions}
                    onClick={caption}
                  >
                    <Icon name="subtitles" />
                  </button>
                  <button type="button" aria-label="Full screen" onClick={full}>
                    <Icon name="full-screen" />
                  </button>
                </div>
              )}
            </div>
          </>
        )}
      </dialog>
    </>
  );
}
