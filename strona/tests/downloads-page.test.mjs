import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { formatSize, loadDownloads } from "../apps/web/src/lib/downloads.js";

const entry = { aplikacja: "one", platforma: "windows", format: "msi", wersja: "1.0.0", adres: "https://downloads.example/one.msi", sha256: "a".repeat(64), rozmiar: 84312064, wymagania: "Windows 10" };

test("rozmiar z przecinkiem dziesiętnym i jednostką", () => {
  assert.equal(formatSize(84312064), "84,3 MB");
  assert.equal(formatSize(2500), "2,5 KB");
  assert.equal(formatSize(1_200_000_000), "1,2 GB");
});

test("brak manifestu daje pustą listę", () => {
  assert.deepEqual(loadDownloads("/nie/ma/takiego/pliku.json"), []);
});

test("pozycje dostają nazwy i są posortowane", async () => {
  const dir = await mkdtemp(join(tmpdir(), "dl-"));
  const file = join(dir, "downloads.json");
  await writeFile(file, JSON.stringify([entry, { ...entry, platforma: "linux", format: "deb" }]));
  const result = loadDownloads(file);
  assert.deepEqual(result.map((item) => item.platformLabel), ["Linux", "Windows"]);
  assert.equal(result[0].appName, "Nexus One");
});

test("nieznana aplikacja w manifeście przerywa budowę", async () => {
  const dir = await mkdtemp(join(tmpdir(), "dl-"));
  const file = join(dir, "downloads.json");
  await writeFile(file, JSON.stringify([{ ...entry, aplikacja: "nieznana" }]));
  assert.throws(() => loadDownloads(file), /nieznaną aplikację/);
});
