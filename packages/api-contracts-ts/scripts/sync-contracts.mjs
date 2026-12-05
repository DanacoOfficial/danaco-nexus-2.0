import { cpSync, mkdirSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const packageDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const contracts = join(packageDir, "..", "..", "contracts", "schemas");
const target = join(packageDir, "data");

mkdirSync(target, { recursive: true });
cpSync(join(contracts, "problems.json"), join(target, "problems.json"));
cpSync(join(contracts, "events"), join(target, "events"), {
  recursive: true,
  filter: (source) => basename(source) !== "fixtures",
});
