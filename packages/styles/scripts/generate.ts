import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { writeComponentCssModule } from "../src/generator/component-css.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
process.stdout.write(`${writeComponentCssModule(packageDir)}\n`);
