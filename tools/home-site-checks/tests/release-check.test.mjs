// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/tests/release-check.test.mjs
// Responsibility:   Implements release-check.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createWorkspace, page } from "./workspace.mjs";
import { lighthouseErrors, medianOf } from "../release/lighthouse.mjs";
import { pageWeights, weightErrors } from "../release/weight.mjs";

const repository = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
const created = [];
afterEach(() => created.splice(0).forEach((workspace) => workspace.remove()));

/** Losowy ciąg słabo kompresowalny, żeby plik po gzip miał zbliżony rozmiar do oryginału. */
const noise = (bytes) => randomBytes(bytes).toString("base64");

function runRelease(workspace) {
  return spawnSync("node", [join(repository, "tools/home-site-checks/release-check.mjs"), "--dist", workspace.dist, "--only", "weight"], {
    encoding: "utf8",
    env: { ...process.env, DANACO_NEXUS_2_WEBSITE_ROOT: repository },
  });
}

describe("release-check (weight)", () => {
  it("kończy się kodem 0 dla lekkiej wersji", () => {
    const workspace = createWorkspace();
    created.push(workspace);
    assert.equal(runRelease(workspace).status, 0);
  });
  it("kończy się kodem 1 przy przekroczeniu progu wagi JS na wersji testowej", () => {
    const heavy = createWorkspace({ production: { "index.html": page('<script src="/app.js"></script>'), "app.js": noise(300 * 1024) } });
    created.push(heavy);
    assert.equal(runRelease(heavy).status, 1);
  });
  it("liczy wagę HTML, CSS i JS po kompresji", () => {
    const workspace = createWorkspace({ production: { "index.html": page('<link rel="stylesheet" href="/a.css"><script src="/a.js"></script>'), "a.css": "body{}", "a.js": "let a=1;" } });
    created.push(workspace);
    const [weights] = pageWeights(workspace.dist).filter((item) => item.path === "/");
    assert.ok(weights.total > weights.script && weights.script > 0);
    assert.deepEqual(weightErrors([weights]), []);
  });
});

describe("progi Lighthouse", () => {
  const perfect = { scores: { performance: 1, accessibility: 1, "best-practices": 1, seo: 1 }, lcp: 900, cls: 0, tbt: 0 };
  it("przepuszcza wynik 100 z dobrymi metrykami", () => assert.deepEqual(lighthouseErrors("/", "mobile", perfect), []));
  it("odrzuca kategorię poniżej 100 na telefonie", () => assert.equal(lighthouseErrors("/", "mobile", { ...perfect, scores: { ...perfect.scores, performance: 0.99 } }).length, 1));
  it("odrzuca LCP powyżej progu na komputerze", () => assert.equal(lighthouseErrors("/", "desktop", { ...perfect, lcp: 1200 }).length, 1));
  it("odrzuca CLS i TBT powyżej progu na telefonie", () => assert.equal(lighthouseErrors("/", "mobile", { ...perfect, cls: 0.05, tbt: 400 }).length, 2));
  it("liczy medianę przebiegów", () => assert.equal(medianOf([{ ...perfect, lcp: 3000 }, perfect, perfect]).lcp, 900));
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
