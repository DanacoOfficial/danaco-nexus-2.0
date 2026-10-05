import { cpSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const packageDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const contracts = join(packageDir, "..", "..", "contracts");
const target = join(packageDir, "data", "rozszerzenia");

mkdirSync(target, { recursive: true });
cpSync(
  join(contracts, "rozszerzenia", "premium-targets.schema.json"),
  join(target, "premium-targets.schema.json"),
);
