import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, option, root } from "./shared.mjs";
import { loadPages } from "./html.mjs";
import { serve } from "./release/serve.mjs";
import { pageWeights, weightErrors } from "./release/weight.mjs";
import { browserErrors } from "./release/browser.mjs";
import { lighthouseErrors, measure } from "./release/lighthouse.mjs";

/** Ścieżki Lighthouse z `[accessibility] paths` w nexus-release.toml. */
function lighthousePaths() {
  const toml = readFileSync(join(root, "nexus-release.toml"), "utf8");
  const list = /\[accessibility\][\s\S]*?\npaths\s*=\s*\[([^\]]*)\]/.exec(toml)?.[1] ?? "";
  return [...list.matchAll(/"([^"]+)"/g)].map((match) => match[1]);
}

/**
 * Kontrola wersji (architektura-witryna.md, rozdział „Kontrola wersji”): kod wyjścia 1 przy przekroczeniu któregokolwiek progu.
 * `--only` wybiera części: weight, browser, lighthouse (domyślnie wszystkie); `--runs` to liczba przebiegów Lighthouse.
 */
const dist = distDirectory();
const parts = option("only", "weight,browser,lighthouse").split(",");
const runs = Number(option("runs", "3"));
const pages = loadPages(dist).map((page) => page.path).filter((path) => path !== "/404");
const errors = [];
const summary = { pages: pages.length, parts };

if (parts.includes("weight")) {
  const weights = pageWeights(dist);
  summary.weights = weights;
  errors.push(...weightErrors(weights));
}
if (parts.includes("browser") || parts.includes("lighthouse")) {
  const server = await serve(dist);
  try {
    if (parts.includes("browser")) errors.push(...(await browserErrors(server.url, pages)));
    if (parts.includes("lighthouse")) {
      summary.lighthouse = {};
      for (const path of lighthousePaths()) {
        for (const preset of ["mobile", "desktop"]) {
          const result = await measure(server.url, path, preset, runs);
          summary.lighthouse[`${preset} ${path}`] = result;
          errors.push(...lighthouseErrors(path, preset, result));
        }
      }
    }
  } finally {
    server.close();
  }
}
const checksDirectory = join(dist, "..", "checks");
mkdirSync(checksDirectory, { recursive: true });
writeFileSync(join(checksDirectory, "summary.json"), `${JSON.stringify({ ...summary, errors }, null, 2)}\n`);
finish("release-check", errors, `${pages.length} stron: wszystkie progi 9.2 dotrzymane (${parts.join(", ")})`);
