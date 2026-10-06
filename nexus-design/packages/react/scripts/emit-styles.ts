import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { bundleCss } from "@nexus/design-styles";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const target = join(packageDir, "dist", "styles.css");
mkdirSync(dirname(target), { recursive: true });
writeFileSync(target, bundleCss());
process.stdout.write(`${target}\n`);
