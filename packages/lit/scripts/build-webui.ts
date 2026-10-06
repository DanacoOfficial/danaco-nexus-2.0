import { mkdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { buildWebui } from "./webui-bundle.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const target = join(packageDir, "dist", "webui", "nexus-lit.webui.js");

mkdirSync(dirname(target), { recursive: true });
await buildWebui(join(packageDir, "dist", "index.js"), target);

const source = readFileSync(target, "utf8");
if (source.includes("ReactiveElement")) {
  throw new Error("nexus-lit.webui.js zawiera kod Lit; Lit ma być importem zewnętrznym.");
}
process.stdout.write(`${target}\n`);
