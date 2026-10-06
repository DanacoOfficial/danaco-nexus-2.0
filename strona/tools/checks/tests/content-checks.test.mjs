import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import { createWorkspace, products, runCheck } from "./workspace.mjs";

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
