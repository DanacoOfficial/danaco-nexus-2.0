import { existsSync } from "node:fs";
import { appRegistryPath, productsPath, readJson } from "./shared.mjs";

const FREE_APP_IDS = ["mail", "one", "cloud", "photos", "calendar", "contacts", "password", "wallet", "chat", "search"];
const products = readJson(productsPath);
const errors = [];

const entries = [products.home, ...products.aplikacje, ...products.premium.uslugi];
const ids = entries.map((entry) => entry.id);

if (new Set(ids).size !== ids.length) errors.push("powtórzony identyfikator pozycji");
if (products.home.id !== "home" || products.home.rodzaj !== "fundament") errors.push("home musi mieć id home i rodzaj fundament");
if (products.aplikacje.some((entry) => entry.rodzaj !== "free")) errors.push("każda pozycja w aplikacje musi mieć rodzaj free");
if (products.premium.uslugi.some((entry) => entry.rodzaj !== "premium")) errors.push("każda pozycja w premium.uslugi musi mieć rodzaj premium");

const freeIds = products.aplikacje.map((entry) => entry.id).sort();
if (JSON.stringify(freeIds) !== JSON.stringify([...FREE_APP_IDS].sort())) {
  errors.push(`identyfikatory aplikacji Free to ${freeIds.join(",")}, oczekiwano ${FREE_APP_IDS.join(",")}`);
}

const areaCodes = new Set(products.obszary.map((area) => area.kod));
for (const entry of entries) {
  if (entry.obszar && !areaCodes.has(entry.obszar)) errors.push(`${entry.id}: nieznany obszar ${entry.obszar}`);
  for (const link of entry.polaczenia ?? []) {
    if (!ids.includes(link.z)) errors.push(`${entry.id}: połączenie z nieznaną pozycją ${link.z}`);
    if (link.z === entry.id) errors.push(`${entry.id}: połączenie z samą sobą`);
  }
}
const orders = products.aplikacje.map((entry) => entry.kolejnosc);
if (new Set(orders).size !== orders.length) errors.push("powtórzona kolejność aplikacji");
for (const area of products.obszary) {
  if (!products.aplikacje.some((entry) => entry.obszar === area.kod) && area.kod !== "tozsamosc") errors.push(`obszar ${area.kod} bez aplikacji`);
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
console.log(`registry: spójność treści potwierdzona (1 fundament, ${products.aplikacje.length} free, ${products.premium.uslugi.length} premium)`);
