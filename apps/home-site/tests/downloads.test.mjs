// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/tests/downloads.test.mjs
// Responsibility:   Implements downloads.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { mkdtemp, writeFile, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { validateDownloads, checkUrls } from "../../../tools/home-site-downloads/downloads.mjs";

const run = promisify(execFile);
const sampleChecksum = "a".repeat(64);
let server;
let baseUrl;
let tempDir;

const entry = (overrides = {}) => ({
  app: "one", platform: "windows", format: "msi", version: "1.2.3",
  address: `${baseUrl}/files/one.msi`, sha256: sampleChecksum, size: 1024, requirements: "Windows 10 lub nowszy", ...overrides,
});

before(async () => {
  server = http.createServer((request, response) => {
    if (request.url === "/files/one.msi") return response.writeHead(200).end();
    if (request.url === "/redirect") return response.writeHead(302, { location: "/files/one.msi" }).end();
    response.writeHead(404).end();
  });
  await new Promise((ready) => server.listen(0, "127.0.0.1", ready));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  tempDir = await mkdtemp(join(tmpdir(), "downloads-"));
});
after(() => server.close());

test("poprawna pozycja przechodzi schemat", async () => {
  assert.deepEqual(await validateDownloads([entry({ address: "https://downloads.example/one.msi" })]), []);
});

test("schemat odrzuca zły skrót, brak pola, nieznane pole i pustą listę", async () => {
  const valid = entry({ address: "https://downloads.example/one.msi" });
  assert.ok((await validateDownloads([{ ...valid, sha256: "xyz" }])).length);
  const withoutRequirements = Object.fromEntries(Object.entries(valid).filter(([key]) => key !== "requirements"));
  assert.match((await validateDownloads([withoutRequirements]))[0], /brak pola requirements/);
  assert.match((await validateDownloads([{ ...valid, extra: 1 }]))[0], /nieznane pole/);
  assert.ok((await validateDownloads([])).length);
  assert.ok((await validateDownloads([{ ...valid, address: "http://downloads.example/one.msi" }])).length);
});

test("schemat odrzuca duplikat pozycji", async () => {
  const valid = entry({ address: "https://downloads.example/one.msi" });
  assert.match((await validateDownloads([valid, valid]))[0], /duplikat/);
});

test("kontrola schematu z pliku przechodzi i kończy kodem 1 dla niepoprawnego", async () => {
  const file = join(tempDir, "downloads.json");
  const script = new URL("../../../tools/home-site-downloads/check-downloads.mjs", import.meta.url).pathname;
  await writeFile(file, JSON.stringify([entry({ address: "https://downloads.example/one.msi" })]));
  assert.match((await run("node", [script, file])).stdout, /1 pozycji zgodnych/);
  await writeFile(file, JSON.stringify([entry()]));
  await assert.rejects(run("node", [script, file]), (error) => error.code === 1 && /wzorcem/.test(error.stderr));
});

test("checkUrls: 200 i przekierowanie do 200 przechodzą, 404 zgłaszany, wyjątek pomijany", async () => {
  assert.deepEqual(await checkUrls([`${baseUrl}/files/one.msi`, `${baseUrl}/redirect`]), []);
  assert.deepEqual(await checkUrls([`${baseUrl}/missing.msi`]), [`${baseUrl}/missing.msi: HTTP 404`]);
  assert.deepEqual(await checkUrls([`${baseUrl}/missing.msi`], [`${baseUrl}/missing.msi`]), []);
  assert.equal((await checkUrls(["http://127.0.0.1:1/x"])).length, 1);
});

test("fetch-downloads zapisuje poprawny manifest i odrzuca niepoprawny", async () => {
  const script = new URL("../../../tools/home-site-downloads/fetch-downloads.mjs", import.meta.url).pathname;
  const source = join(tempDir, "manifest.json");
  const output = join(tempDir, "inputs", "downloads.json");
  await writeFile(source, JSON.stringify([entry({ address: "https://downloads.example/one.msi" })]));
  await run("node", [script, source, output]);
  assert.equal(JSON.parse(await readFile(output, "utf8")).length, 1);
  await writeFile(source, JSON.stringify([entry({ address: "https://downloads.example/one.msi", size: 0 })]));
  await assert.rejects(run("node", [script, source, output]), (error) => error.code === 1 && /poniżej minimum/.test(error.stderr));
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
