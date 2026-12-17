// Match the UI to its own engine instance. Neither address can point off the device.
const port = typeof window === "undefined" ? 3000 : Number(window.location.port);
const offset = port >= 3000 && port < 3100 ? port - 3000 : 0;
export const engineOrigin = `http://127.0.0.1:${8787 + offset}`;
export const localOrigin = `http://localhost:${3000 + offset}`;
