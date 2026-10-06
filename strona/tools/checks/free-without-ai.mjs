import { existsSync } from "node:fs";
import { collectStrings, distDirectory, finish, isCustomerText, productsPath, readJson } from "./shared.mjs";
import { loadPages, visibleText } from "./html.mjs";

const LETTER = "\\p{L}";
const FORBIDDEN_WORDS = [
  "AI",
  "asystent[\\p{L}]*",
  "agent[\\p{L}]*",
  "model[\\p{L}]*\\s+językow[\\p{L}]*",
  "sztuczn[\\p{L}]*\\s+inteligencj[\\p{L}]*",
];
const PATTERN = new RegExp(`(?<!${LETTER})(?:${FORBIDDEN_WORDS.join("|")})(?!${LETTER})`, "giu");
const FREE_PAGES = (path) => path === "/" || path === "/nexus-home" || path.startsWith("/aplikacje");

/** Fragmenty premium (odpowiednik elementów `[data-premium]`) mogą nazywać Agenta Nexus. */
const isPremiumPath = (path) =>
  /(^|\.)punktyPremium(\[|$|\.)/.test(path) || path === "strony.glowna.premium" || path.startsWith("strony.glowna.premium.") || path.startsWith("premium");

const errors = collectStrings(readJson(productsPath), "", isPremiumPath)
  .filter(({ path }) => isCustomerText(path))
  .flatMap(({ path, text }) => [...text.matchAll(PATTERN)].map((match) => `„${match[0]}” w ${path}`));

const dist = distDirectory();
const pages = existsSync(dist) ? loadPages(dist).filter((page) => FREE_PAGES(page.path)) : [];
for (const page of pages) {
  for (const match of visibleText(page.root, { skipPremium: true }).matchAll(PATTERN)) errors.push(`„${match[0]}” na stronie ${page.path} poza elementem premium`);
}
finish("free-without-ai", errors, `0 wystąpień zakazanych słów poza elementami premium (treść i ${pages.length} stron HTML)`);
