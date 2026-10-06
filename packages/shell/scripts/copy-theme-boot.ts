import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const target = join(packageDir, "dist", "theme-boot.js");
mkdirSync(dirname(target), { recursive: true });
copyFileSync(join(packageDir, "src", "theme-boot.js"), target);
process.stdout.write(`${target}\n`);
