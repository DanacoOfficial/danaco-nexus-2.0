// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/prices.mjs
// Responsibility:   Implements prices.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, inputsDirectory, readJson } from "./shared.mjs";
import { jsonLdBlocks, listFiles, loadPages, visibleText } from "./html.mjs";

const AMOUNT = /(\d[\d\s\u00a0.,]*?)\s?(?:zł|PLN)(?![\p{L}])/gu;

const normalize = (value) => String(value).replace(/[\s\u00a0]/g, "").replace(",", ".").replace(/\.0+$/, "").replace(/(\.\d*?)0+$/, "$1");

/** Wszystkie liczby z cennika (liście JSON będące liczbami albo napisami liczbowymi) jako dozwolone kwoty. */
function allowedAmounts(pricing) {
  const allowed = new Set(["0"]);
  const walk = (node) => {
    if (typeof node === "number" || (typeof node === "string" && /^\d+([.,]\d+)?$/.test(node))) allowed.add(normalize(node));
    else if (Array.isArray(node)) node.forEach(walk);
    else if (node && typeof node === "object") Object.values(node).forEach(walk);
  };
  walk(pricing);
  return allowed;
}

function* offerPrices(node) {
  if (Array.isArray(node)) for (const item of node) yield* offerPrices(item);
  else if (node && typeof node === "object") {
    if ("price" in node) yield node.price;
    for (const value of Object.values(node)) yield* offerPrices(value);
  }
}

/** Pochodzenie pliku: suma pliku musi zgadzać się z wpisem źródła; źródło "stub" dopuszcza tylko PR. */
function provenanceErrors(pricingPath) {
  const sourcePath = join(inputsDirectory, "pricing.source.json");
  if (!existsSync(sourcePath)) return [];
  const source = readJson(sourcePath);
  const errors = [];
  const sum = createHash("sha256").update(readFileSync(pricingPath)).digest("hex");
  if (source.sha256 !== sum) errors.push("suma inputs/pricing.json różni się od sumy w pricing.source.json");
  if (source.component === "stub" && process.env.GITHUB_EVENT_NAME === "push") errors.push("cennik zastępczy nie jest dopuszczony na push do main");
  return errors;
}

function planErrors(pricing, pages) {
  const plans = pricing.premium?.plans ?? [];
  const html = pages.map((page) => visibleText(page.root)).join(" ");
  const onPricingPage = pages.some((page) => page.path === "/cennik");
  return plans.flatMap((plan) => {
    const mentioned = html.includes(plan.name ?? plan.code);
    if (plan.internal && mentioned) return [`plan wewnętrzny ${plan.code} występuje w HTML`];
    if (onPricingPage && plan.sellable && !plan.internal && !mentioned) return [`plan ${plan.code} nie ma wiersza na /cennik`];
    return [];
  });
}

const dist = distDirectory();
const pricingPath = join(inputsDirectory, "pricing.json");
const pricing = existsSync(pricingPath) ? readJson(pricingPath) : null;
const allowed = allowedAmounts(pricing);
const pages = loadPages(dist);
const errors = pricing ? [...provenanceErrors(pricingPath), ...planErrors(pricing, pages)] : [];

for (const page of pages) {
  for (const match of visibleText(page.root).matchAll(AMOUNT)) {
    if (!allowed.has(normalize(match[1]))) errors.push(`${page.path}: kwota „${match[0].trim()}” spoza cennika`);
  }
  for (const block of jsonLdBlocks(page.root)) {
    for (const price of offerPrices(block)) {
      if (!allowed.has(normalize(price))) errors.push(`${page.path}: cena ${price} w danych strukturalnych spoza cennika`);
    }
  }
}
finish("prices-consistent", errors, `${pages.length} stron, kwoty zgodne z cennikiem (${listFiles(inputsDirectory).includes("pricing.json") ? "inputs/pricing.json" : "brak cennika: dozwolona tylko cena 0"})`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
