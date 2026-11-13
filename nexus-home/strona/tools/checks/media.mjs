import { existsSync } from "node:fs";
import { join } from "node:path";
import { przekroczenia, suma } from "../media/manifest.mjs";
import { readUsedMedia } from "../media/used.mjs";
import { finish, option, root } from "./shared.mjs";

/** Pliki mediów użyte na stronach: wpis w manifeście, limity rozmiaru mediów i (gdy katalog mediów jest dostępny) zgodne sumy. */
const mediaRoot = option("media", process.env.NEXUS_MEDIA_DIR ?? join(root, "apps/web/inputs/media"));
const { files, manifest } = readUsedMedia(root);
const bySha = new Map(manifest.pliki.map((entry) => [entry.sciezka, entry]));
const errors = [];

for (const file of files) if (!bySha.has(file)) errors.push(`plik ${file} nie ma wpisu w manifeście`);
for (const exceeded of przekroczenia(files.filter((file) => bySha.has(file)).map((file) => bySha.get(file)))) {
  errors.push(`${exceeded.sciezka}: ${exceeded.rodzaj} ${exceeded.rozmiar} B > ${exceeded.limit} B`);
}
let verified = 0;
if (existsSync(mediaRoot)) {
  for (const file of files.filter((candidate) => bySha.has(candidate))) {
    try {
      if ((await suma(join(mediaRoot, file))) !== bySha.get(file).sha256) errors.push(`suma pliku ${file} różna od manifestu`);
      else verified += 1;
    } catch {
      errors.push(`brak pliku mediów ${file}`);
    }
  }
}
finish("media", errors, `${files.length} użytych plików mediów w manifeście i w limitach rozmiaru mediów, sumy sprawdzone dla ${verified}`);
