import { collectStrings, isCustomerText, productsPath, readJson } from "./shared.mjs";

const LETTER = "\\p{L}";
const FORBIDDEN_WORDS = [
  "AI",
  "asystent[\\p{L}]*",
  "agent[\\p{L}]*",
  "model[\\p{L}]*\\s+językow[\\p{L}]*",
  "sztuczn[\\p{L}]*\\s+inteligencj[\\p{L}]*",
];
const PATTERN = new RegExp(`(?<!${LETTER})(?:${FORBIDDEN_WORDS.join("|")})(?!${LETTER})`, "giu");

/** Fragmenty premium (odpowiednik elementów `[data-premium]`) mogą nazywać Agenta Nexus. */
const isPremiumPath = (path) =>
  /(^|\.)punktyPremium(\[|$|\.)/.test(path) || path === "strony.glowna.premium" || path.startsWith("strony.glowna.premium.") || path.startsWith("premium");

const matches = collectStrings(readJson(productsPath), "", isPremiumPath)
  .filter(({ path }) => isCustomerText(path))
  .flatMap(({ path, text }) => [...text.matchAll(PATTERN)].map((match) => ({ path, word: match[0] })));

if (matches.length) {
  matches.forEach(({ path, word }) => console.error(`free-without-ai: „${word}” w ${path}`));
  console.error(`free-without-ai: ${matches.length} wystąpień poza elementami premium`);
  process.exit(1);
}
console.log("free-without-ai: 0 wystąpień zakazanych słów poza elementami premium");
