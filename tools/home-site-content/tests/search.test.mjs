import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { search } from "../../../apps/home-site/src/scripts/search.js";

const index = [
  { title: "Praca głosem", path: "/pomoc/ai/praca-glosem", kind: "Pomoc", app: "Nexus AI", excerpt: "Dyktuj polecenia zamiast pisać.", tags: "", body: "Włącz mikrofon i mów." },
  { title: "Zakres pracy", path: "/wiedza/zakres-pracy", kind: "Centrum wiedzy", app: "", excerpt: "Ile pracy mieści plan.", tags: "plan", body: "Zakres pracy odnawia się co miesiąc." },
];

describe("wyszukiwarka", () => {
  it("znajduje pozycję po frazie z tytułu bez względu na polskie znaki", () => assert.equal(search(index, "glosem")[0].path, "/pomoc/ai/praca-glosem"));
  it("wymaga wszystkich słów zapytania", () => assert.deepEqual(search(index, "praca mikrofon").map((entry) => entry.path), ["/pomoc/ai/praca-glosem"]));
  it("tytuł ma pierwszeństwo przed treścią", () => assert.equal(search(index, "praca")[0].path, "/pomoc/ai/praca-glosem"));
  it("zwraca pustą listę dla pustego zapytania i braku trafień", () => {
    assert.deepEqual(search(index, "  "), []);
    assert.deepEqual(search(index, "zzzz"), []);
  });
});
