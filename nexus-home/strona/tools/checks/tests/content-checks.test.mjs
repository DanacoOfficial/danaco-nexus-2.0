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
  it("odrzuca pozycję bez wymaganego pola", () => assert.equal(runCheck("data-schema.mjs", withProducts((content) => delete content.aplikacje[0].opis)).code, 1));
});

describe("data-schema katalog narzędzi", () => {
  it("odrzuca narzędzie bez przykładowego polecenia", () => {
    const tools = JSON.parse(readFileSync(join(repository, "apps/web/src/data/agent-tools.json"), "utf8"));
    delete tools.dziedziny[0].narzedzia[0].przyklad;
    const workspace = createWorkspace({ data: { "agent-tools.json": tools } });
    created.push(workspace);
    assert.equal(runCheck("data-schema.mjs", workspace).code, 1);
  });
});

describe("media", () => {
  const manifest = () => JSON.parse(readFileSync(join(repository, "deploy/media.json"), "utf8"));
  const withManifest = (change) => {
    const content = manifest();
    change(content);
    const workspace = createWorkspace({ extra: { "deploy/media.json": content } });
    created.push(workspace);
    return workspace;
  };
  it("przepuszcza media z manifestu w budżetach", () => assert.equal(runCheck("media.mjs", withManifest(() => {}), ["--media", "/nieistnieje"]).code, 0));
  it("odrzuca plik użyty na stronie bez wpisu w manifeście", () => {
    assert.equal(runCheck("media.mjs", withManifest((content) => { content.pliki = content.pliki.filter((entry) => entry.sciezka !== "film/nexus-60s.mp4"); })).code, 1);
  });
  it("odrzuca plik użyty na stronie ponad limit rozmiaru mediów", () => {
    assert.equal(runCheck("media.mjs", withManifest((content) => { content.pliki.find((entry) => entry.sciezka === "film/nexus-60s.mp4").rozmiar = 50 * 1024 * 1024; })).code, 1);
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
  it("odrzuca powtórzony identyfikator", () => assert.equal(runCheck("registry.mjs", withProducts((content) => { content.aplikacje[1].id = content.aplikacje[0].id; })).code, 1));
  it("odrzuca różnicę względem rejestru aplikacji", () => {
    const workspace = withProducts(() => {});
    workspace.write("apps/web/inputs/app-registry.json", { apps: [{ id: "home" }] });
    assert.equal(runCheck("registry.mjs", workspace).code, 1);
  });
});

describe("language", () => {
  it("odrzuca pauzę zamiast półpauzy w tekście dla klienta", () => assert.equal(runCheck("language.mjs", withProducts((content) => { content.aplikacje[0].haslo = "Poczta — szybka i prosta"; })).code, 1));
});
