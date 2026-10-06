import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { writeCssFiles } from "../src/generator/component-css.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
for (const file of writeCssFiles(packageDir)) {
  process.stdout.write(`${file}\n`);
}
