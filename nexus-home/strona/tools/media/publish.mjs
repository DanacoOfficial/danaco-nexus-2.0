import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { przekroczenia, suma } from "./manifest.mjs";
import { readUsedMedia } from "./used.mjs";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const mediaRoot = process.env.NEXUS_MEDIA_DIR ?? join(root, "apps/web/inputs/media");
const target = join(root, "apps/web/public/media");
const require = process.argv.includes("--require");

const { files, manifest } = readUsedMedia(root);
const bySha = new Map(manifest.pliki.map((entry) => [entry.sciezka, entry]));
const errors = [];

for (const file of files) if (!bySha.has(file)) errors.push(`plik ${file} użyty na stronach nie ma wpisu w manifeście deploy/media.json`);
for (const exceeded of przekroczenia(files.filter((file) => bySha.has(file)).map((file) => bySha.get(file)))) {
  errors.push(`${exceeded.sciezka}: ${exceeded.rodzaj} ${exceeded.rozmiar} B przekracza limit rozmiaru mediów ${exceeded.limit} B`);
}

if (!existsSync(mediaRoot)) {
  if (require) errors.push(`brak katalogu mediów ${mediaRoot} (ustaw NEXUS_MEDIA_DIR)`);
  else console.log(`publish-media: brak katalogu mediów ${mediaRoot}; pliki mediów dostarcza krok dostarczania (${files.length} użytych)`);
} else if (!errors.length) {
  rmSync(target, { recursive: true, force: true });
  for (const file of files) {
    const source = join(mediaRoot, file);
    if (!existsSync(source)) {
      errors.push(`brak pliku mediów ${file}`);
      continue;
    }
    if ((await suma(source)) !== bySha.get(file).sha256) {
      errors.push(`suma pliku ${file} różna od manifestu`);
      continue;
    }
    mkdirSync(dirname(join(target, file)), { recursive: true });
    cpSync(source, join(target, file));
  }
  if (!errors.length) console.log(`publish-media: skopiowano ${files.length} plików z sumą zgodną z manifestem`);
}

if (errors.length) {
  errors.forEach((error) => console.error(`publish-media: ${error}`));
  process.exit(1);
}
