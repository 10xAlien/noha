// Docker only. Serve the static export and a loopback-only encrypted vault mirror.
import { randomBytes } from "node:crypto";
import { readFile, rename, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, resolve, sep } from "node:path";

const root = resolve("dist/wallet");
const port = Number(process.env.NOHA_PORT ?? 3000);
const hosts = new Set([`localhost:${port}`, `127.0.0.1:${port}`, "127.0.0.1:3000"]);
const config = JSON.parse(await readFile("vercel.json", "utf8"));
const types = {
  ".js": "text/javascript",
  ".css": "text/css",
  ".html": "text/html",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
  ".webm": "video/webm",
  ".wasm": "application/wasm",
  ".txt": "text/plain",
  ".md": "text/plain",
  ".png": "image/png",
};

async function mirror(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (
    req.headers["x-noha-vault"] !== "1" ||
    (req.method !== "GET" && req.headers.origin !== `http://${req.headers.host}`)
  ) {
    return res.writeHead(403).end();
  }
  const cookie = req.headers.cookie?.match(/(?:^|; )nohaVault=([a-f0-9]{64})(?:;|$)/)?.[1];
  const id = cookie ?? randomBytes(32).toString("hex");
  if (!cookie)
    res.setHeader(
      "Set-Cookie",
      `nohaVault=${id}; HttpOnly; SameSite=Strict; Path=/__vault; Max-Age=34560000`,
    );
  const file = resolve("vaults", id);
  switch (req.method) {
    case "GET": {
      const data = await readFile(file).catch((e) => {
        if (e.code !== "ENOENT") throw e;
        return null;
      });
      return res.writeHead(data ? 200 : 204, { "Content-Type": "application/json" }).end(data);
    }
    case "PUT": {
      let body = "";
      req.setEncoding("utf8");
      for await (const chunk of req) {
        body += chunk;
        if (body.length > 2_000_000) return res.writeHead(413).end();
      }
      const { version, iv, ciphertext } = JSON.parse(body);
      if (version !== "noha.replay.1" || typeof iv !== "string" || typeof ciphertext !== "string")
        return res.writeHead(400).end();
      const tmp = `${file}.${randomBytes(16).toString("hex")}`;
      await writeFile(tmp, JSON.stringify({ version, iv, ciphertext }), {
        mode: 0o600,
        flag: "wx",
      });
      await rename(tmp, file);
      return res.writeHead(204).end();
    }
    case "DELETE":
      await rm(file, { force: true });
      return res.writeHead(204).end();
    default:
      return res.writeHead(405).end();
  }
}

createServer(async (req, res) => {
  try {
    for (const { key, value } of config.headers[0].headers) res.setHeader(key, value);
    if (!hosts.has(req.headers.host)) return res.writeHead(403).end();
    const path = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
    if (path === "/__vault") return await mirror(req, res);
    if (!["GET", "HEAD"].includes(req.method)) return res.writeHead(405).end();
    const file = resolve(root, `.${path}`, extname(path) ? "" : "index.html");
    if (!file.startsWith(root + sep)) return res.writeHead(403).end();
    const data = await readFile(file);
    res
      .writeHead(200, {
        "Content-Type": types[extname(file)] ?? "application/octet-stream",
        "Content-Length": data.length,
      })
      .end(data);
  } catch (e) {
    res.writeHead(e.code === "ENOENT" ? 404 : 400).end();
  }
}).listen(3000, "0.0.0.0", () =>
  console.log(`Noha · Replayed EEG · Stellar testnet · Open http://localhost:${port}`),
);
