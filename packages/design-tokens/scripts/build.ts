import { join } from "node:path";
import { buildTokens } from "../src/generator/build.ts";

const packageDir = join(import.meta.dirname, "..");
const written = await buildTokens(join(packageDir, "tokens"), join(packageDir, "dist"));
process.stdout.write(
  `Zbudowano ${String(written.length)} plików tokenów w ${join(packageDir, "dist")}\n`,
);
