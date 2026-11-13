import { existsSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, inputsDirectory, readJson } from "./shared.mjs";
import { listFiles } from "./html.mjs";

const KIND_PATHS = { wiedza: "/wiedza", blog: "/blog", strona: "/strony" };
const itemFile = (item) => (item.kind === "pomoc" ? `pomoc/${item.app}/${item.slug}.html` : `${KIND_PATHS[item.kind].slice(1)}/${item.slug}.html`);

/**
 * Strony treści (architektura-witryna.md, rozdział „Mapa stron”): każda pozycja eksportu ma stronę w obu wariantach,
 * strona kategorii pomocy powstaje dla każdej aplikacji z artykułami, a liczba stron /problemy/* równa się liczbie typów w katalogu.
 */
const dist = distDirectory();
const variants = [dist, join(dist, "..", "site-staging")].filter(existsSync);
const contentPath = join(inputsDirectory, "content.json");
const problemsPath = join(inputsDirectory, "problems.json");
const errors = [];
let checked = 0;

if (!existsSync(contentPath)) errors.push("brak inputs/content.json: nie ma z czego sprawdzić pokrycia stron");
if (!existsSync(problemsPath)) errors.push("brak inputs/problems.json: nie ma z czego sprawdzić stron problemów");
if (!errors.length) {
  const { items } = readJson(contentPath);
  const { types } = readJson(problemsPath);
  for (const directory of variants) {
    const name = directory.split("/").pop();
    const files = new Set(listFiles(directory));
    for (const item of items) {
      checked += 1;
      if (!files.has(itemFile(item))) errors.push(`${name}: brak strony ${itemFile(item)} dla pozycji ${item.kind}/${item.slug}`);
    }
    for (const app of new Set(items.filter((item) => item.kind === "pomoc").map((item) => item.app))) {
      if (!files.has(`pomoc/${app}.html`)) errors.push(`${name}: brak strony kategorii pomoc/${app}.html`);
    }
    const problemPages = [...files].filter((file) => /^problemy\/[^/]+\.html$/.test(file));
    if (problemPages.length !== types.length) errors.push(`${name}: stron /problemy/* jest ${problemPages.length}, a typów w katalogu ${types.length}`);
    for (const file of ["pomoc.html", "pomoc/szukaj.html", "pomoc/search-index.json", "wiedza.html", "blog.html", "blog/atom.xml", "blog/rss.xml"]) {
      if (!files.has(file)) errors.push(`${name}: brak pliku ${file}`);
    }
  }
}
finish("content-pages", errors, `${checked} pozycji w ${variants.length} wariantach ma strony, liczba stron problemów zgodna z katalogiem`);
