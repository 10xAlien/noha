import { execFileSync } from "node:child_process";
import { readFile, writeFile } from "node:fs/promises";
import { compile } from "json-schema-to-typescript";

const schema = JSON.parse(
  execFileSync(
    ".venv/bin/python",
    [
      "-c",
      "from noha.protocol import Protocol; import json; print(json.dumps(Protocol.model_json_schema()))",
    ],
    { env: { ...process.env, PYTHONPATH: "services/neuro" }, encoding: "utf8" },
  ),
);
// Preserve named model definitions and avoid generating aliases for scalar field titles.
function visit(value) {
  if (!value || typeof value !== "object") return;
  if (value.properties) {
    for (const field of Object.values(value.properties)) delete field.title;
  }
  for (const child of Object.values(value)) visit(child);
}
visit(schema);
for (const model of Object.values(schema.$defs)) {
  if (model.title.startsWith("Channels[Annotated"))
    model.title = model.properties.AF7.type === "array" ? "Samples" : "ContactQuality";
  if (model.title.startsWith("Message["))
    model.title = `${model.properties.type.const.replace(/(^|\.)([a-z])/g, (_, _prefix, char) =>
      char.toUpperCase(),
    )}Event`;
}
schema.properties.event.title = "EngineEvent";
const types = await compile(structuredClone(schema), "Protocol", {
  bannerComment: "// Generated from noha.protocol by make protocol. Do not edit.",
  maxItems: -1,
  additionalProperties: false,
});
for (const [file, data] of [
  ["schema.json", `${JSON.stringify(schema, null, 2)}\n`],
  ["index.d.ts", types],
]) {
  const path = `packages/protocol/${file}`;
  if (!process.argv.includes("--check")) await writeFile(path, data);
  else if ((await readFile(path, "utf8")) !== data)
    throw new Error(`${path} is stale. Run make protocol.`);
}
