export const hosted = process.env.NEXT_PUBLIC_NOHA_SITE === "1";
export function consoleLink(view?: string) {
  return (hosted ? "/demo/" : "/") + (view ? `?view=${view}` : "");
}
