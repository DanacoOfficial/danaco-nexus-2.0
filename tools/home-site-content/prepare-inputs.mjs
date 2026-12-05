/**
 * Przygotowuje wejścia budowy w apps/home-site/inputs: content.json (eksport treści wersja 2) i problems.json (katalog typów problemów).
 * Istniejących plików nie nadpisuje (zapisuje je potok); `--force` wymusza ponowny zapis.
 * Źródła: --content albo CONTENT_EXPORT_FILE (plik wersji 2), --problems albo PROBLEMS_FILE; bez nich migawka portalu
 * (apps/home-site/src/data/portal-content-v1.json) przez adapter wersji 1 na 2 i migawka katalogu problemów.
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { convertV1ToV2 } from "./adapter.mjs";
import { inputsDirectory, option, readJson, root } from "../home-site-checks/shared.mjs";

const force = process.argv.includes("--force");
const data = (name) => join(root, "apps/home-site/src/data", name);
mkdirSync(inputsDirectory, { recursive: true });

function writeOnce(name, produce) {
  const target = join(inputsDirectory, name);
  if (existsSync(target) && !force) return console.log(`prepare-inputs: ${name} istnieje, bez zmian`);
  writeFileSync(target, `${JSON.stringify(produce(), null, 1)}\n`);
  console.log(`prepare-inputs: zapisano ${name}`);
}

writeOnce("content.json", () => {
  const source = option("content", process.env.CONTENT_EXPORT_FILE);
  if (source) return readJson(source);
  const snapshot = readJson(data("portal-content-v1.json"));
  const newest = Object.values(snapshot.kinds).flat().map((entry) => entry.updated_at || entry.published_at).sort().pop();
  return convertV1ToV2(snapshot, newest);
});

writeOnce("problems.json", () => {
  const source = option("problems", process.env.PROBLEMS_FILE);
  return source ? JSON.parse(readFileSync(source, "utf8")) : readJson(data("problems.snapshot.json"));
});
