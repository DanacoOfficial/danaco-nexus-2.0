import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const packagesDir = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const LIMITS = [
  { file: join(packagesDir, "design-tokens/dist/css/tokens.css"), maxBytes: 12 * 1024 },
];

let failed = false;
for (const { file, maxBytes } of LIMITS) {
  const size = gzipSync(readFileSync(file)).length;
  const verdict = size <= maxBytes ? "w limicie" : "PRZEKROCZONY LIMIT";
  process.stdout.write(`${file}: ${String(size)} B gzip z ${String(maxBytes)} B (${verdict})\n`);
  if (size > maxBytes) failed = true;
}
if (failed) process.exit(1);
