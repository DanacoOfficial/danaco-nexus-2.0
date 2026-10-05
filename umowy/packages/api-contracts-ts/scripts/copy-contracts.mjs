import { cpSync, mkdirSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const packageDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const contracts = join(packageDir, "..", "..", "contracts");
const target = join(packageDir, "data");

mkdirSync(target, { recursive: true });
cpSync(join(contracts, "problemy.json"), join(target, "problemy.json"));
cpSync(join(contracts, "zdarzenia"), join(target, "zdarzenia"), {
  recursive: true,
  filter: (source) => basename(source) !== "fixtures",
});
