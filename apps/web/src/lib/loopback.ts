// Match the UI to its own engine instance. Neither address can point off the device.
const port = typeof window === "undefined" ? 3000 : Number(window.location.port);
const offset = port >= 3000 && port < 3100 ? port - 3000 : 0;
export const engineOrigin = `http://127.0.0.1:${Number(process.env.NEXT_PUBLIC_NOHA_ENGINE_PORT) || 8787 + offset}`;
export const localOrigin = `http://localhost:${port || 3000}`;

// The launcher supplies a random capability in a URL fragment. Remove it
// before navigating and keep it scoped to this local browser session.
export function pairing() {
  const match = /^#pair=([a-f0-9]{64})$/.exec(location.hash);
  if (match?.[1]) {
    sessionStorage.setItem("noha.pair", match[1]);
    history.replaceState(history.state, "", location.pathname + location.search);
  }
  return sessionStorage.getItem("noha.pair");
}

export function pairedHeaders(): Record<string, string> {
  const key = pairing();
  return key ? { "X-Noha-Pairing": key } : {};
}
