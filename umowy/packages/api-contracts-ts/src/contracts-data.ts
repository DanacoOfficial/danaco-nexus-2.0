import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const packageDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const repositoryContracts = join(packageDir, "..", "..", "contracts");

/** W zbudowanym pakiecie pliki leżą w `data/`; w drzewie źródłowym czytane są z `contracts/` repozytorium. */
export function contractsDir(): string {
  const bundled = join(packageDir, "data");
  return existsSync(bundled) ? bundled : repositoryContracts;
}

const cache = new Map<string, unknown>();

export function loadJson<T = unknown>(relativePath: string): T {
  if (!cache.has(relativePath)) {
    cache.set(relativePath, JSON.parse(readFileSync(join(contractsDir(), relativePath), "utf-8")));
  }
  return cache.get(relativePath) as T;
}
