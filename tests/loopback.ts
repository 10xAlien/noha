const offset = Number(process.env.NOHA_INSTANCE ?? "0");
if (!Number.isInteger(offset) || offset < 0 || offset > 99)
  throw Error("Choose a Noha instance from 0 to 99");
export const port = 3000 + offset;
export const webUrl = `http://127.0.0.1:${port}`;
export const localUrl = `http://localhost:${port}`;
export const engineUrl = `http://127.0.0.1:${8787 + offset}`;
