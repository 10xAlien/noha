"use client";
import { type KeyboardEvent, useEffect, useRef, useState } from "react";
import { useInteractive } from "./controls";
import { captions, captionTrack, chapterAt, chapters, chapterTrack, clock, duration } from "./film";
import { Hero3D } from "./Hero3D";
import { Icon, Logo, Start } from "./kit";

function Film({ close }: { close: () => void }) {
  const container = useRef<HTMLFieldSetElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(false);
  const [poster, setPoster] = useState(true);
  const [error, setError] = useState(false);
  const [time, setTime] = useState(0);
  const [expanded, setExpanded] = useState(false);
  const [muted, setMuted] = useState(false);
  const [subtitles, setSubtitles] = useState(() => {
    try {
      return localStorage.getItem("noha-captions") !== "false";
    } catch {
      return true;
    }
  });
  const [hover, setHover] = useState<number>();
  const [hidden, setHidden] = useState(false);
  const timer = useRef<number>(undefined);
  const ended = time >= duration && !error;
  const chapterIndex = chapterAt(time);
  const chapter = chapters[chapterIndex];
  const paused = !playing && !poster && !ended;
  const currentCaption = captions.findLast(({ at }) => at <= time)?.name;
  const showChapters = paused || error;

  function reveal() {
    clearTimeout(timer.current);
    setHidden(false);
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      timer.current = window.setTimeout(() => setHidden(true), 2500);
    }
  }
  useEffect(() => {
    const el = container.current;
    const fullscreen = () => setExpanded(document.fullscreenElement === el);
    const pauseHidden = () => {
      if (document.hidden) video.current?.pause();
    };
    document.addEventListener("fullscreenchange", fullscreen);
    document.addEventListener("visibilitychange", pauseHidden);
    el?.focus();
    return () => {
      clearTimeout(timer.current);
      document.removeEventListener("fullscreenchange", fullscreen);
      document.removeEventListener("visibilitychange", pauseHidden);
    };
  }, []);

  function seek(target: number) {
    const media = video.current;
    if (!media) return;
    const value = Math.min(duration, Math.max(0, target));
    setPoster(false);
    setTime(value);
    if (value >= duration) media.pause();
    media.currentTime = value;
    reveal();
  }
  function play(at = ended ? 0 : time) {
    const media = video.current;
    if (!media) return;
    if (error) {
      setError(false);
      media.load();
    }
    seek(at);
    setPlaying(true);
    container.current?.focus({ preventScroll: true });
    void media.play().catch((cause: unknown) => {
      if (media !== video.current || (cause instanceof DOMException && cause.name === "AbortError"))
        return;
      setError(true);
      setPlaying(false);
    });
  }
  function toggle() {
    if (playing) video.current?.pause();
    else play();
    reveal();
  }

  async function full() {
    const el = container.current;
    if (!el) return;
    if (document.fullscreenElement === el) await document.exitFullscreen();
    else if (expanded) setExpanded(false);
    else {
      // A dialog itself cannot enter fullscreen. Expand the film inside it instead.
      try {
        await el.requestFullscreen();
      } catch {
        setExpanded(true);
      }
    }
  }
  function caption() {
    setSubtitles(!subtitles);
    try {
      localStorage.setItem("noha-captions", String(!subtitles));
    } catch {
      /* Keep the preference in the open player when storage is disabled. */
    }
  }
  function key(e: KeyboardEvent) {
    if (e.ctrlKey || e.altKey || e.metaKey) return;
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
        seek(duration);
        break;
      case "m":
        setMuted(!muted);
        break;
      case "f":
        void full();
        break;
      case "c":
        caption();
        break;
      default:
        return;
    }
    e.preventDefault();
  }

  return (
    <fieldset
      ref={container}
      className="site-player"
      data-expanded={expanded}
      tabIndex={-1}
      aria-label="Film controls"
      onKeyDown={key}
      onPointerMove={reveal}
      onPointerDown={reveal}
    >
      <div className="site-between">
        <span>
          The story{" "}
          <small>
            {poster || ended
              ? `2 min · ${subtitles ? "Captions on" : "Captions off"}`
              : `Chapter ${chapterIndex + 1} of ${chapters.length} · ${chapter.name}`}
          </small>
        </span>
        <button type="button" aria-label="Close video" className="site-orb" onClick={close}>
          <Icon name="close" />
        </button>
      </div>
      <div className="site-stage" data-playing={playing} data-ended={ended}>
        <video
          ref={video}
          muted={muted}
          width="1024"
          height="576"
          playsInline
          preload="metadata"
          aria-label="Why your mind is the key"
          src="/story/noha.webm"
          onError={() => {
            setError(true);
            setPlaying(false);
            setPoster(false);
          }}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onTimeUpdate={(event) => setTime(Math.min(event.currentTarget.currentTime, duration))}
          onEnded={() => {
            setPlaying(false);
            setTime(duration);
            container.current?.focus({ preventScroll: true });
          }}
        >
          <track kind="captions" srcLang="en" label="English" src={captionTrack} />
          <track kind="chapters" srcLang="en" label="Chapters" src={chapterTrack} />
        </video>
        {(poster || ended) && (
          <div className="site-scene" aria-hidden="true">
            <Hero3D />
          </div>
        )}
        {poster && (
          <div className="site-story-title">
            <small>01 – 05 · Two minutes</small>
            <h3>Why your mind is the key</h3>
          </div>
        )}
        {error ? (
          <div className="site-retry">
            <p role="alert">The video didn’t load.</p>
            <button type="button" className="ui-button" onClick={() => play()}>
              Retry
            </button>
          </div>
        ) : ended ? (
          <div className="site-stack">
            <Logo />
            <h2>Your mind is the key.</h2>
            <div className="site-actions">
              <button className="site-button ui-button" type="button" onClick={toggle}>
                <Icon name="restart" /> Watch again
              </button>
              <Start />
            </div>
            <small>Stellar testnet</small>
          </div>
        ) : (
          <button
            type="button"
            className={playing ? "site-pause-target" : "site-play"}
            onClick={toggle}
            aria-label={playing ? "Pause film" : poster ? "Play" : "Resume"}
          >
            {!playing && <Icon name="play" />}
          </button>
        )}
        {playing && subtitles && !error && <p className="site-subtitles">{currentCaption}</p>}
        {showChapters && (
          <div className="site-chapters">
            <small>Chapters</small>
            {chapters.map((c, i) => (
              <button
                type="button"
                key={c.at}
                aria-current={i === chapterIndex ? "step" : undefined}
                onClick={() => play(c.at)}
              >
                <small>0{i + 1}</small>
                {c.name} <small>{clock(c.at)}</small>
              </button>
            ))}
          </div>
        )}
        {!poster && !error && (
          <div className="site-timeline" data-hidden={playing && hidden}>
            <button type="button" aria-label={playing ? "Pause" : "Play"} onClick={toggle}>
              <Icon name={playing ? "pause" : "play"} />
            </button>
            <small>{clock(time)} / 2:00</small>
            <div className="site-track">
              {chapters.slice(1).map(({ at }) => (
                <i aria-hidden="true" style={{ left: `${(100 * at) / duration}%` }} key={at} />
              ))}
              <input
                aria-label="Seek"
                type="range"
                min={0}
                max={duration}
                value={Math.floor(time)}
                aria-valuetext={`${clock(time)} of 2:00, ${chapter.name}`}
                onChange={(e) => seek(Number(e.target.value))}
                onPointerMove={(e) => {
                  const rect = e.currentTarget.getBoundingClientRect();
                  setHover(
                    Math.max(
                      0,
                      Math.min(duration, (duration * (e.clientX - rect.left)) / rect.width),
                    ),
                  );
                }}
                onPointerLeave={() => setHover(undefined)}
              />
              {hover !== undefined && (
                <span
                  className="site-tooltip"
                  aria-hidden="true"
                  style={{ left: `${(100 * hover) / duration}%` }}
                >
                  {chapterAt(hover) + 1} · {chapters[chapterAt(hover)].name}{" "}
                  <small>{clock(hover)}</small>
                </span>
              )}
            </div>
            <button type="button" aria-label="Captions" aria-pressed={subtitles} onClick={caption}>
              <Icon name="subtitles" />
            </button>
            <button
              type="button"
              aria-label={muted ? "Unmute" : "Mute"}
              onClick={() => setMuted(!muted)}
            >
              <Icon name={muted ? "volume-cross" : "volume-loud"} />
            </button>
            <button
              type="button"
              aria-label={expanded ? "Exit full screen" : "Full screen"}
              onClick={() => void full()}
            >
              <Icon name="full-screen" />
            </button>
          </div>
        )}
      </div>
    </fieldset>
  );
}

export function Story() {
  const ready = useInteractive();
  const player = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        className="site-video"
        disabled={!ready}
        onClick={() => {
          setOpen(true);
          player.current?.showModal();
        }}
      >
        <span className="site-orb">
          <Icon name="play" />
        </span>
        Play video <small>2 min</small>
      </button>
      <dialog
        aria-label="The story"
        className="site-story"
        ref={player}
        onClose={() => setOpen(false)}
      >
        {open && <Film close={() => player.current?.close()} />}
      </dialog>
    </>
  );
}
