"use client";
import { useEffect, useRef, useState } from "react";
import { useInteractive } from "./controls";
import { Icon } from "./kit";
import { signature, signatureTx } from "./signature";

// Replays a real ML-DSA-44 signature from Stellar testnet as lattice glyphs.
// It never signs anything: the bytes come from a recorded transaction.
const bytes = Uint8Array.from(atob(signature), (c) => c.charCodeAt(0));
const columns = 55;
const rows = bytes.length / columns;
const duration = 1800;
const format = new Intl.NumberFormat("en-US");

function paint(canvas: HTMLCanvasElement, count: number) {
  const context = canvas.getContext("2d");
  if (!context) return;
  const scale = Math.min(devicePixelRatio, 2);
  const width = canvas.clientWidth;
  const cell = width / columns;
  if (canvas.width !== Math.round(width * scale)) {
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(cell * rows * scale);
  }
  const style = getComputedStyle(canvas);
  const ink = style.getPropertyValue("--ink-50").trim() || "#f4f5f7";
  const accent = style.getPropertyValue("--blue-300").trim() || "#aec2ff";
  context.setTransform(scale, 0, 0, scale, 0, 0);
  context.clearRect(0, 0, width, cell * rows);
  context.lineWidth = Math.max(1, cell * 0.12);
  context.lineCap = "round";
  const r = cell * 0.32;
  for (let i = 0; i < bytes.length; i++) {
    const x = (i % columns) * cell + cell / 2;
    const y = Math.floor(i / columns) * cell + cell / 2;
    const byte = bytes[i] ?? 0;
    const waiting = i >= count;
    context.globalAlpha = waiting ? 0.09 : 0.3 + ((byte & 63) / 63) * 0.7;
    context.strokeStyle = !waiting && byte > 247 ? accent : ink;
    context.beginPath();
    const turn = byte >> 6;
    if (turn === 0) {
      context.moveTo(x - r, y);
      context.lineTo(x + r, y);
    } else if (turn === 1) {
      context.moveTo(x - r, y + r);
      context.lineTo(x + r, y - r);
    } else if (turn === 2) {
      context.moveTo(x, y - r);
      context.lineTo(x, y + r);
    } else {
      context.moveTo(x - r, y - r);
      context.lineTo(x + r, y + r);
    }
    context.stroke();
  }
  context.globalAlpha = 1;
}

export function SignStream() {
  const ready = useInteractive();
  const canvas = useRef<HTMLCanvasElement>(null);
  const counter = useRef<HTMLSpanElement>(null);
  const shown = useRef(0);
  const frame = useRef(0);
  const [done, setDone] = useState(false);
  useEffect(() => {
    const element = canvas.current;
    if (!element) return;
    const redraw = () => paint(element, shown.current);
    const sizes = new ResizeObserver(redraw);
    sizes.observe(element);
    return () => {
      sizes.disconnect();
      cancelAnimationFrame(frame.current);
    };
  }, []);
  function sign() {
    const element = canvas.current;
    if (!element) return;
    cancelAnimationFrame(frame.current);
    setDone(false);
    const update = (count: number) => {
      shown.current = count;
      paint(element, count);
      if (counter.current) counter.current.textContent = format.format(count);
      if (count === bytes.length) setDone(true);
    };
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return update(bytes.length);
    const start = performance.now();
    const step = (now: number) => {
      const count = Math.min(bytes.length, Math.round(((now - start) / duration) * bytes.length));
      update(count);
      if (count < bytes.length) frame.current = requestAnimationFrame(step);
    };
    frame.current = requestAnimationFrame(step);
  }
  return (
    <div className="site-panel nx-sign-panel">
      <div className="site-between">
        <div>
          <small>Replay of a real signature</small>
          <h3>ML-DSA-44 · 2,420 bytes</h3>
        </div>
        <code className="nx-count">
          <span ref={counter}>0</span> / {format.format(bytes.length)}
        </code>
      </div>
      <canvas
        ref={canvas}
        className="nx-glyphs"
        role="img"
        aria-label={`The ${format.format(bytes.length)} bytes of an ML-DSA-44 signature drawn as lattice glyphs`}
      />
      <div className="site-between">
        <button type="button" className="ui-button primary" disabled={!ready} onClick={sign}>
          <Icon name="pen-new-square" />
          {done ? "Sign again" : "Sign"}
        </button>
        <a
          className="site-link"
          href={`https://stellar.expert/explorer/testnet/tx/${signatureTx}`}
          rel="noreferrer"
          target="_blank"
        >
          From testnet tx {signatureTx.slice(0, 4)}…{signatureTx.slice(-4)}
          <Icon name="arrow-right-up" />
        </a>
      </div>
      <p className="nx-note" aria-live="polite">
        {done
          ? "Streamed all 2,420 bytes. The account's ML-DSA verifier accepted this signature on Stellar testnet."
          : "Sign replays the signature from a 1 XLM testnet payment. Nothing is signed here."}
      </p>
    </div>
  );
}
