"use client";
import { useRef, useState } from "react";
import { useInteractive } from "./controls";
import { Icon } from "./kit";

// The trailer is self-hosted and loads only after the lightbox opens.
export function Trailer({ length }: { length: string }) {
  const ready = useInteractive();
  const box = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  const [failed, setFailed] = useState(false);
  return (
    <>
      <button
        type="button"
        className="site-video"
        disabled={!ready}
        onClick={() => {
          setFailed(false);
          setOpen(true);
          box.current?.showModal();
        }}
      >
        <span className="site-orb">
          <Icon name="play" />
        </span>
        Watch the trailer <small>{length}</small>
      </button>
      <dialog ref={box} aria-label="Trailer" className="nx-trailer" onClose={() => setOpen(false)}>
        {open && (
          <div className="nx-trailer-frame">
            {failed ? (
              <p role="alert">The trailer didn’t load. Check your connection and try again.</p>
            ) : (
              // biome-ignore lint/a11y/useMediaCaption: the trailer has no speech; its text is on screen.
              <video
                src="/story/trailer.mp4"
                poster="/story/trailer.jpg"
                controls
                autoPlay
                playsInline
                preload="auto"
                onError={() => setFailed(true)}
              />
            )}
            <button
              type="button"
              className="site-orb"
              aria-label="Close trailer"
              onClick={() => box.current?.close()}
            >
              <Icon name="close" />
            </button>
          </div>
        )}
      </dialog>
    </>
  );
}
