// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/tests/content-checks.test.mjs
// Responsibility:   Implements content-checks.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createWorkspace, products, repository, runCheck } from "./workspace.mjs";

const created = [];
afterEach(() => created.splice(0).forEach((workspace) => workspace.remove()));
const withProducts = (change) => {
  const content = products();
  change(content);
  const item = createWorkspace({ data: { "products.json": content } });
  created.push(item);
  return item;
};

describe("data-schema", () => {
  it("przepuszcza treść zgodną ze schematem", () => assert.equal(runCheck("data-schema.mjs", withProducts(() => {})).code, 0));
  it("odrzuca pozycję bez wymaganego pola", () => assert.equal(runCheck("data-schema.mjs", withProducts((content) => delete content.apps[0].description)).code, 1));
});

describe("data-schema katalog narzędzi", () => {
  it("odrzuca narzędzie bez przykładowego polecenia", () => {
    const tools = JSON.parse(readFileSync(join(repository, "apps/home-site/src/data/agent-tools.json"), "utf8"));
    delete tools.domains[0].tools[0].example;
    const workspace = createWorkspace({ data: { "agent-tools.json": tools } });
    created.push(workspace);
    assert.equal(runCheck("data-schema.mjs", workspace).code, 1);
  });
});

describe("media", () => {
  const manifest = () => JSON.parse(readFileSync(join(repository, "apps/home-site/media-manifest.json"), "utf8"));
  const withManifest = (change) => {
    const content = manifest();
    change(content);
    const workspace = createWorkspace({ extra: { "apps/home-site/media-manifest.json": content } });
    created.push(workspace);
    return workspace;
  };
  it("przepuszcza media z manifestu w budżetach", () => assert.equal(runCheck("media.mjs", withManifest(() => {}), ["--media", "/nieistnieje"]).code, 0));
  it("odrzuca plik użyty na stronie bez wpisu w manifeście", () => {
    assert.equal(runCheck("media.mjs", withManifest((content) => { content.files = content.files.filter((entry) => entry.path !== "film/nexus-60s.mp4"); })).code, 1);
  });
  it("odrzuca plik użyty na stronie ponad limit rozmiaru mediów", () => {
    assert.equal(runCheck("media.mjs", withManifest((content) => { content.files.find((entry) => entry.path === "film/nexus-60s.mp4").size = 50 * 1024 * 1024; })).code, 1);
  });
  it("odrzuca brak pliku w katalogu mediów", () => {
    const directory = mkdtempSync(join(tmpdir(), "media-"));
    try {
      assert.equal(runCheck("media.mjs", withManifest(() => {}), ["--media", directory]).code, 1);
    } finally {
      rmSync(directory, { recursive: true, force: true });
    }
  });
});

describe("registry-consistent", () => {
  it("przepuszcza spójną treść", () => assert.equal(runCheck("registry.mjs", withProducts(() => {})).code, 0));
  it("odrzuca powtórzony identyfikator", () => assert.equal(runCheck("registry.mjs", withProducts((content) => { content.apps[1].id = content.apps[0].id; })).code, 1));
  it("odrzuca różnicę względem rejestru aplikacji", () => {
    const workspace = withProducts(() => {});
    workspace.write("apps/home-site/inputs/app-registry.json", { apps: [{ id: "home" }] });
    assert.equal(runCheck("registry.mjs", workspace).code, 1);
  });
});

describe("language", () => {
  it("odrzuca pauzę zamiast półpauzy w tekście dla klienta", () => assert.equal(runCheck("language.mjs", withProducts((content) => { content.apps[0].tagline = "Poczta — szybka i prosta"; })).code, 1));
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
