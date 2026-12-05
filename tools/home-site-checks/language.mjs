// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/language.mjs
// Responsibility:   Implements language.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { agentToolsPath, collectStrings, isCustomerText, legalContentPath, productsPath, readJson } from "./shared.mjs";

const LANGUAGETOOL_URL = process.env.LANGUAGETOOL_URL ?? "http://127.0.0.1:13010";
const CHUNK_CHARS = 12000;
const exceptions = readJson(join(dirname(fileURLToPath(import.meta.url)), "language-exceptions.json"));

const LOCAL_RULES = [
  { pattern: /(?<![\p{L}-])[Ss]am(?:a|o|i|e|ego|emu|ym|ej|ą|ych|ymi)?(?![\p{L}-])/u, message: "forma „sam” w tekście dla klienta (decyzja redakcji)", allowedAfter: /\b(?:ten|ta|to|te|tę|tej|tego|tym|tą|tych|taki|takie|jeden|jedno|jak|tak)\s+$/i },
  { pattern: /[Ff]unkcjonalno(?:ść|ści|ścią|ściach|ściami)(?![\p{L}])/u, message: "„funkcjonalności” zamiast nazwy funkcji" },
  { pattern: /(?<![\p{L}."'/-])Login(?![\p{L}(:="'])/u, message: "„Login” zamiast „logowanie” albo „nazwa użytkownika”" },
  { pattern: /—/u, message: "pauza „—” zamiast półpauzy „–” (decyzja redakcji)" },
  { pattern: /\b(?:z|ze|w|we|do|od|dla|na|o|przez|pod|po|bez|za|u|przy|nad|dzięki)[  ]+Danaco[  ]Nexus(?![\p{L}])/u, message: "nazwa „Danaco Nexus” bez końcówki przypadka" },
];
const TRAILING_PERIOD = /\.\s*$/;
const HEADING_FIELDS = /(^|\.)(naglowek|tytul|haslo)$|\.seo\.tytul$/;

/** Teksty dokumentów prawnych jako zdania: bez znaczników pogrubienia, bez fragmentów kodu, komórki tabel jako osobne wiersze. */
function legalTexts() {
  const plain = (text) => text.replace(/`[^`]*`/g, "wpis").replace(/\*\*/g, "").replace(/\s+/g, " ").trim();
  return readJson(legalContentPath).documents.flatMap((document) => [
    { path: `${document.document}.title`, text: document.title },
    { path: `${document.document}.description`, text: document.description },
    ...document.content.flatMap((section) => [
      { path: `${document.document}.${section.id}.title`, text: section.title },
      ...section.body.split("\n").filter((line) => !/^\|?\s*:?-{3,}/.test(line)).flatMap((line) => (line.startsWith("|") ? line.split("|").map((cell) => cell.trim().replace(/^./, (first) => first.toUpperCase())) : [line.replace(/^- /, "")])).map((text) => ({ path: `${document.document}.${section.id}.body`, text: plain(text) })).filter((entry) => entry.text),
    ]),
  ]);
}

const problemHelpPath = join(dirname(productsPath), "problem-help.json");
const texts = [...collectStrings(readJson(productsPath)), ...collectStrings(readJson(problemHelpPath), "problem-help"), ...collectStrings(readJson(agentToolsPath), "narzedzia-agenta")].filter(({ path }) => isCustomerText(path)).concat(legalTexts());
const remarks = [];

for (const { path, text } of texts) {
  for (const { pattern, message, allowedAfter } of LOCAL_RULES) {
    const match = pattern.exec(text);
    if (match && !(allowedAfter && allowedAfter.test(text.slice(0, match.index)))) {
      remarks.push(`${path}: ${message}: „${match[0]}”`);
    }
  }
  if (HEADING_FIELDS.test(path.replace(/\[\d+\]/g, "")) && TRAILING_PERIOD.test(text)) {
    remarks.push(`${path}: kropka na końcu nagłówka`);
  }
}

function isException({ rule, fragment, context }) {
  if (exceptions.skipped_rules.some((entry) => entry.rule === rule)) return true;
  if ((rule.startsWith("MORFOLOGIK") || rule.startsWith("NIETYPOWA_KOMBINACJA")) && exceptions.words.some((entry) => entry.word.toLowerCase() === fragment.toLowerCase())) return true;
  return exceptions.accepted_matches.some((entry) => entry.rule === rule && entry.fragment === fragment && (!entry.context || context.includes(entry.context)));
}

function splitIntoChunks() {
  const chunks = [];
  let current = { text: "", spans: [] };
  for (const { path, text } of texts) {
    if (current.text.length + text.length > CHUNK_CHARS) {
      chunks.push(current);
      current = { text: "", spans: [] };
    }
    current.spans.push({ start: current.text.length, path });
    current.text += `${text}\n\n`;
  }
  chunks.push(current);
  return chunks;
}

async function checkWithLanguageTool() {
  for (const chunk of splitIntoChunks()) {
    const response = await fetch(`${LANGUAGETOOL_URL}/v2/check`, {
      method: "POST",
      headers: { "content-type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ language: "pl-PL", level: "picky", text: chunk.text }),
    });
    if (!response.ok) throw new Error(`LanguageTool odpowiedział ${response.status}`);
    for (const match of (await response.json()).matches) {
      const found = { rule: match.rule.id, fragment: chunk.text.slice(match.offset, match.offset + match.length), context: match.context.text };
      if (isException(found)) continue;
      const span = [...chunk.spans].reverse().find((item) => item.start <= match.offset);
      remarks.push(`${span.path}: LanguageTool ${found.rule}: „${found.fragment}”: ${match.message}`);
    }
  }
}

try {
  await checkWithLanguageTool();
} catch (error) {
  console.error(`language: LanguageTool niedostępny pod ${LANGUAGETOOL_URL}: ${error.message}`);
  process.exit(2);
}

if (remarks.length) {
  remarks.forEach((remark) => console.error(`language: ${remark}`));
  console.error(`language: ${remarks.length} uwag`);
  process.exit(1);
}
console.log(`language: ${texts.length} tekstów bez uwag (LanguageTool pl-PL picky i reguły redakcji)`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
