// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/tests/downloads-page.test.mjs
// Responsibility:   Implements downloads-page.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { formatSize, loadDownloads } from "../src/lib/downloads.js";

const entry = { app: "one", platform: "windows", format: "msi", version: "1.0.0", address: "https://downloads.example/one.msi", sha256: "a".repeat(64), size: 84312064, requirements: "Windows 10" };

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
  await writeFile(file, JSON.stringify([entry, { ...entry, platform: "linux", format: "deb" }]));
  const result = loadDownloads(file);
  assert.deepEqual(result.map((item) => item.platformLabel), ["Linux", "Windows"]);
  assert.equal(result[0].appName, "Nexus One");
});

test("nieznana aplikacja w manifeście przerywa budowę", async () => {
  const dir = await mkdtemp(join(tmpdir(), "dl-"));
  const file = join(dir, "downloads.json");
  await writeFile(file, JSON.stringify([{ ...entry, app: "nieznana" }]));
  assert.throws(() => loadDownloads(file), /nieznaną aplikację/);
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
