#!/usr/bin/env node
// Kontrole pobierania: schemat-danych (domyślnie) oraz odnosniki-zewnetrzne (--urls: każdy adres odpowiada HTTP 200).
// Użycie: check-downloads.mjs [plik] [--urls] [--exceptions=plik.json]
import { readFile } from "node:fs/promises";
import { validateDownloads, checkUrls } from "./downloads.mjs";

const args = process.argv.slice(2);
const flags = args.filter((a) => a.startsWith("--"));
const file = args.find((a) => !a.startsWith("--")) ?? "apps/home-site/inputs/downloads.json";
const exceptionsFile = flags.find((f) => f.startsWith("--exceptions="))?.slice("--exceptions=".length);
const entries = JSON.parse(await readFile(file, "utf8"));
const errors = await validateDownloads(entries);

if (!errors.length && flags.includes("--urls")) {
  const exceptions = exceptionsFile ? JSON.parse(await readFile(exceptionsFile, "utf8")) : [];
  errors.push(...(await checkUrls(entries.map((entry) => entry.address), exceptions)));
}

if (errors.length) {
  console.error(errors.join("\n"));
  process.exit(1);
}
console.log(`Pobieranie: ${entries.length} pozycji zgodnych${flags.includes("--urls") ? ", adresy odpowiadają HTTP 200" : ""}.`);
