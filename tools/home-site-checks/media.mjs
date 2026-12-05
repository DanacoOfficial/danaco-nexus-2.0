import { existsSync } from "node:fs";
import { join } from "node:path";
import { exceedances, sum } from "../home-site-media/manifest.mjs";
import { readUsedMedia } from "../home-site-media/used.mjs";
import { finish, option, root } from "./shared.mjs";

/** Pliki mediów użyte na stronach: wpis w manifeście, limity rozmiaru mediów i (gdy katalog mediów jest dostępny) zgodne sumy. */
const mediaRoot = option("media", process.env.NEXUS_MEDIA_DIR ?? join(root, "apps/home-site/inputs/media"));
const { files, manifest } = readUsedMedia(root);
const bySha = new Map(manifest.files.map((entry) => [entry.path, entry]));
const errors = [];

for (const file of files) if (!bySha.has(file)) errors.push(`plik ${file} nie ma wpisu w manifeście`);
for (const exceeded of exceedances(files.filter((file) => bySha.has(file)).map((file) => bySha.get(file)))) {
  errors.push(`${exceeded.path}: ${exceeded.kind} ${exceeded.size} B > ${exceeded.limit} B`);
}
let verified = 0;
if (existsSync(mediaRoot)) {
  for (const file of files.filter((candidate) => bySha.has(candidate))) {
    try {
      if ((await sum(join(mediaRoot, file))) !== bySha.get(file).sha256) errors.push(`suma pliku ${file} różna od manifestu`);
      else verified += 1;
    } catch {
      errors.push(`brak pliku mediów ${file}`);
    }
  }
}
finish("media", errors, `${files.length} użytych plików mediów w manifeście i w limitach rozmiaru mediów, sumy sprawdzone dla ${verified}`);
