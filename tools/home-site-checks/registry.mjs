// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/registry.mjs
// Responsibility:   Implements registry.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync } from "node:fs";
import { appRegistryPath, productsPath, readJson } from "./shared.mjs";

const FREE_APP_IDS = ["mail", "one", "cloud", "photos", "calendar", "contacts", "password", "wallet", "chat", "search"];
const products = readJson(productsPath);
const errors = [];

const entries = [products.home, ...products.apps, ...products.premium.services];
const ids = entries.map((entry) => entry.id);

if (new Set(ids).size !== ids.length) errors.push("powtórzony identyfikator pozycji");
if (products.home.id !== "home" || products.home.kind !== "foundation") errors.push("home musi mieć id home i rodzaj fundament");
if (products.apps.some((entry) => entry.kind !== "free")) errors.push("każda pozycja w aplikacje musi mieć rodzaj free");
if (products.premium.services.some((entry) => entry.kind !== "premium")) errors.push("każda pozycja w premium.uslugi musi mieć rodzaj premium");

const freeIds = products.apps.map((entry) => entry.id).sort();
if (JSON.stringify(freeIds) !== JSON.stringify([...FREE_APP_IDS].sort())) {
  errors.push(`identyfikatory aplikacji Free to ${freeIds.join(",")}, oczekiwano ${FREE_APP_IDS.join(",")}`);
}

const areaCodes = new Set(products.areas.map((area) => area.code));
for (const entry of entries) {
  if (entry.area && !areaCodes.has(entry.area)) errors.push(`${entry.id}: nieznany obszar ${entry.area}`);
  for (const link of entry.connections ?? []) {
    if (!ids.includes(link.app)) errors.push(`${entry.id}: połączenie z nieznaną pozycją ${link.app}`);
    if (link.app === entry.id) errors.push(`${entry.id}: połączenie z samą sobą`);
  }
}
const orders = products.apps.map((entry) => entry.order);
if (new Set(orders).size !== orders.length) errors.push("powtórzona kolejność aplikacji");
for (const area of products.areas) {
  if (!products.apps.some((entry) => entry.area === area.code) && area.code !== "identity") errors.push(`obszar ${area.code} bez aplikacji`);
}

if (existsSync(appRegistryPath)) {
  const registry = readJson(appRegistryPath);
  const registryIds = (registry.apps ?? registry).map((entry) => entry.id).sort();
  if (JSON.stringify(registryIds) !== JSON.stringify([...ids].sort())) errors.push("zbiór id w products.json różni się od rejestru aplikacji");
}

if (errors.length) {
  errors.forEach((error) => console.error(`registry: ${error}`));
  process.exit(1);
}
console.log(`registry: spójność treści potwierdzona (1 fundament, ${products.apps.length} free, ${products.premium.services.length} premium)`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
