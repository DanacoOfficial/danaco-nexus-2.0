// Generuje src/generated/timeline.ts z JSON Schema w contracts/media-timeline.
// Z flagą --check nie zapisuje pliku, tylko kończy się błędem, gdy plik jest nieaktualny.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { compileFromFile } from "json-schema-to-typescript";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const schemaPath = resolve(packageDir, "../../contracts/media-timeline/timeline-1.json");
const outputPath = resolve(packageDir, "src/generated/timeline.ts");

const banner =
  "// Plik generowany poleceniem `pnpm generate` z contracts/media-timeline/timeline-1.json; nie edytować ręcznie.";
const generated = await compileFromFile(schemaPath, {
  bannerComment: banner,
  additionalProperties: false,
  unreachableDefinitions: true,
  format: true,
});

if (process.argv.includes("--check")) {
  const current = await readFile(outputPath, "utf8").catch(() => "");
  if (current !== generated) {
    console.error("src/generated/timeline.ts jest nieaktualny wobec schematu: uruchom `pnpm generate`.");
    process.exit(1);
  }
} else {
  await mkdir(dirname(outputPath), { recursive: true });
  await writeFile(outputPath, generated, "utf8");
}
