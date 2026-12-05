// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/cta.mjs
// Responsibility:   Implements cta.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, inputsDirectory, productsPath, readJson } from "./shared.mjs";
import { loadPages } from "./html.mjs";

const LOGIN_PATH = "/api/home/v1/auth/login";
const ALLOWED = new Set(["screen", "plan", "app", "tier", "source", "return_to"]);
const FORBIDDEN_NAMES = ["aplikacja", "zrodlo", "powrot"];
const SOURCE = /^witryna-[a-z0-9-]{1,72}$/;
const EXTRA_IDS = ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"];

const products = readJson(productsPath);
const appIds = new Set([products.home.id, ...products.apps.map((entry) => entry.id), ...EXTRA_IDS]);
const pricingPath = join(inputsDirectory, "pricing.json");
const tiers = existsSync(pricingPath) ? new Set((readJson(pricingPath).premium?.plans ?? []).map((plan) => plan.code)) : null;

/** Reguły wartości dozwolonych parametrów: zwracają opis błędu albo null. */
const PARAMETER_RULES = {
  screen: (value) => (["login", "register"].includes(value) ? null : `screen=${value}`),
  plan: (value) => (["free", "premium"].includes(value) ? null : `plan=${value}`),
  app: (value) => (appIds.has(value) ? null : `app=${value} spoza rejestru`),
  source: (value) => (SOURCE.test(value) ? null : `source=${value}`),
  tier: (value, params) => (params.get("plan") !== "premium" || (tiers && !tiers.has(value)) ? `tier=${value} poza planem premium albo cennikiem` : null),
  return_to: (value) => (/^(\/|https:\/\/)/.test(value) ? null : `return_to=${value}`),
};

function parameterError(name, value, params) {
  if (FORBIDDEN_NAMES.includes(name)) return `zakazana nazwa parametru ${name}`;
  if (!ALLOWED.has(name)) return `parametr spoza listy: ${name}`;
  return PARAMETER_RULES[name]?.(value, params) ?? null;
}

function queryErrors(params) {
  return [...params].map(([name, value]) => parameterError(name, value, params)).filter(Boolean);
}

const errors = [];
let links = 0;
for (const page of loadPages(distDirectory())) {
  for (const anchor of page.root.querySelectorAll("a[href]")) {
    const href = anchor.getAttribute("href");
    if (/^(https?:\/\/[^/]+)?\/zaloguj/.test(href)) errors.push(`${page.path}: odsyłacz do ekranu logowania ${href}`);
    if (!href.includes(LOGIN_PATH)) continue;
    links += 1;
    const params = new URL(href, "https://example.invalid").searchParams;
    for (const problem of queryErrors(params)) errors.push(`${page.path}: ${problem}`);
    if (params.get("screen") === "register" && !params.has("source")) errors.push(`${page.path}: rejestracja bez parametru source`);
  }
}
finish("cta-parameters", errors, `${links} odsyłaczy do trasy wezwań, parametry poprawne`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
