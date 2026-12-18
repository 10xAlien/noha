// The hosted bundle never requests a vault URL. Docker keeps only ciphertext.
async function request(method: string, body?: string) {
  const response = await fetch("/__vault", {
    method,
    body,
    headers: { "X-Noha-Vault": "1" },
    cache: "no-store",
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw Error("Local vault unavailable. Check the Docker volume and retry.");
  return response;
}
export const mirror =
  process.env.NEXT_PUBLIC_NOHA_DOCKER === "1"
    ? {
        async read() {
          return (await (await request("GET")).text()) || null;
        },
        async write(data: string | null) {
          if (data === null) await request("DELETE");
          else await request("PUT", data);
        },
      }
    : undefined;
