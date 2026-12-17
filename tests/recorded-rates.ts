import { readFileSync } from "node:fs";

type Run = {
  enrolled: number;
  enrollment_failures: number;
  verified_every_reading: number;
  verified_both_final_readings: number;
  by_minute: Record<string, Record<string, number>>;
};

/** Recompute the published ranges per issuance, keeping unusable attempts in the totals. */
export function recordedRates(model: string) {
  const path = `ml/metrics/${model}.json`;
  const { runs }: { runs: Run[] } = JSON.parse(readFileSync(path, "utf8"));
  const range = (count: (run: Run) => number) => {
    const values = runs.map(count);
    if (!values.length || !values.every(Number.isSafeInteger))
      throw new Error(`Incomplete ${model} study`);
    return [...new Set([Math.min(...values), Math.max(...values)])]
      .map((n) => n.toLocaleString("en-US"))
      .join("–");
  };
  const total = (field: string) =>
    range(({ by_minute }) =>
      Object.values(by_minute).reduce((n, row) => n + (row[field] ?? Number.NaN), 0),
    );
  const enrolled = range((r) => r.enrolled);
  return {
    enrollment: `${enrolled}/${range((r) => r.enrolled + r.enrollment_failures)}`,
    owner: `${total("genuine_verified")}/${total("genuine_attempts")}`,
    other: `${total("different_verified")}/${total("different_attempts")}`,
    every: `${range((r) => r.verified_every_reading)}/${enrolled}`,
    both: `${range((r) => r.verified_both_final_readings)}/${enrolled}`,
    unusableOwner: total("genuine_unusable"),
    unusableOther: total("different_unusable"),
  };
}
