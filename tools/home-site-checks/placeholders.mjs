import { distDirectory, finish } from "./shared.mjs";
import { loadPages, visibleText } from "./html.mjs";

const PATTERNS = [
  [/lorem|ipsum/i, "tekst zastępczy"],
  [/\bTODO\b|\bFIXME\b/, "notatka deweloperska"],
  [/Tekst tutaj|Przykładowy tytuł/i, "tekst zastępczy"],
  [/\bundefined\b|\[object Object\]|\bNaN\b/, "wartość techniczna w treści"],
  [/\bnx-icon-[a-z-]+|\b[\w-]+\.(?:json|astro|mjs)\b/, "nazwa pliku albo identyfikator techniczny"],
  [/[{}]/, "niewypełniony znacznik szablonu"],
];

const errors = [];
const pages = loadPages(distDirectory());
for (const page of pages) {
  const text = visibleText(page.root);
  for (const [pattern, label] of PATTERNS) {
    const match = pattern.exec(text);
    if (match) errors.push(`${page.path}: ${label}: „${match[0]}”`);
  }
}
finish("no-placeholders", errors, `${pages.length} stron bez tekstów zastępczych i nazw technicznych`);
