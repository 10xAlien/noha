import v6 from "../../../../ml/metrics/muse-v6-guard.json";
import v7 from "../../../../ml/metrics/muse-v7.json";

const heroic = {
  field: false,
  study: "HEROIC",
  headset: "Muse 2",
  label: "HEROIC · Muse 2",
  first: "Visit 2",
  later: "Return visit",
};
const universe = {
  field: true,
  study: "UNIVERSE",
  headset: "Muse S",
  label: "UNIVERSE · Muse S",
  first: "Lab 1",
  later: "Field",
};

export const museSource = (profile?: string | null) =>
  profile === "v6" || profile === "v7" ? universe : heroic;

export const fieldExamples = (profile?: string | null) =>
  profile === "v7" ? v7.field.verified_pairs_every_run : v6.field.verified_pairs_every_run;
export const fieldRuns = (profile?: string | null) =>
  profile === "v7" ? v7.protocol.runs : v6.field.runs.length;
