import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");

export const productsPath = join(root, "apps/web/src/data/products.json");
export const schemaPath = join(root, "apps/web/src/data/products.schema.json");
export const appRegistryPath = join(root, "apps/web/inputs/app-registry.json");

export function readJson(path) {
  return JSON.parse(readFileSync(path, "utf8"));
}

/** Zwraca wszystkie napisy z drzewa JSON jako pary (path, text) z pominięciem gałęzi, dla których `skip(path)` jest prawdziwe. */
export function collectStrings(node, path = "", skip = () => false, result = []) {
  if (skip(path)) return result;
  if (typeof node === "string") {
    result.push({ path, text: node });
  } else if (Array.isArray(node)) {
    node.forEach((item, index) => collectStrings(item, `${path}[${index}]`, skip, result));
  } else if (node && typeof node === "object") {
    for (const [key, value] of Object.entries(node)) {
      collectStrings(value, path ? `${path}.${key}` : key, skip, result);
    }
  }
  return result;
}

/** Pola techniczne (identyfikatory, kody, nazwy plików, ikony), które nie są tekstem dla klienta. */
const TECHNICAL_FIELDS = new Set(["id", "rodzaj", "obszar", "kod", "ikona", "stan", "z", "agent", "plik", "plakat", "obrazOg", "limityFree", "platformy"]);

export function isCustomerText(path) {
  const last = path.replace(/\[\d+\]/g, "").split(".").pop();
  return !TECHNICAL_FIELDS.has(last);
}
