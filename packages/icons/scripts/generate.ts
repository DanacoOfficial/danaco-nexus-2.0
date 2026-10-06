import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { writeGeneratedFiles } from "../src/generator/generate.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
for (const file of writeGeneratedFiles(packageDir)) {
  process.stdout.write(`${file}\n`);
}
