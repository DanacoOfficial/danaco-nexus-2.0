#!/usr/bin/env node
// Zapisuje manifest pobierania do apps/home-site/inputs/downloads.json po walidacji schematem.
// Użycie: fetch-downloads.mjs <adres https albo plik manifestu> [plik wyjściowy]
import { mkdir, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import { loadManifest, validateDownloads } from "./downloads.mjs";

const [source, output = "apps/home-site/inputs/downloads.json"] = process.argv.slice(2);
if (!source) {
  console.error("Podaj adres https albo ścieżkę manifestu pobierania.");
  process.exit(2);
}

try {
  const entries = await loadManifest(source);
  const errors = await validateDownloads(entries);
  if (errors.length) {
    console.error(`Manifest pobierania niezgodny ze schematem:\n${errors.join("\n")}`);
    process.exit(1);
  }
  await mkdir(dirname(output), { recursive: true });
  await writeFile(output, `${JSON.stringify(entries, null, 2)}\n`);
  console.log(`Zapisano ${entries.length} pozycji do ${output}`);
} catch (error) {
  console.error(error.message);
  process.exit(1);
}
