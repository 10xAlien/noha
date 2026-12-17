import type { ContactQuality } from "@noha/protocol";

export const sites = {
  AF7: "Left forehead",
  AF8: "Right forehead",
  TP9: "Behind left ear",
  TP10: "Behind right ear",
} satisfies Record<keyof ContactQuality, string>;

export function contactAdvice(missing: (keyof ContactQuality)[]) {
  const front = missing.some((name) => name === "AF7" || name === "AF8");
  const ears = missing.some((name) => name === "TP9" || name === "TP10");
  if (front && ears)
    return "Move hair away from the band and seat the ear sensors against your skin.";
  if (front)
    return "Move hair away from the forehead sensors and settle the band above your eyebrows.";
  if (ears) return "Move hair away from the ear sensors and check that they touch your skin.";
  return "All four sensors have contact.";
}
