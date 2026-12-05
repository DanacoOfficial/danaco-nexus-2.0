// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-content/tests/search.test.mjs
// Responsibility:   Implements search.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { search } from "../../../apps/home-site/src/scripts/search.js";

const index = [
  { title: "Praca głosem", path: "/help/ai/praca-glosem", kind: "Pomoc", app: "Nexus AI", excerpt: "Dyktuj polecenia zamiast pisać.", tags: "", body: "Włącz mikrofon i mów." },
  { title: "Zakres pracy", path: "/wiedza/zakres-pracy", kind: "Centrum wiedzy", app: "", excerpt: "Ile pracy mieści plan.", tags: "plan", body: "Zakres pracy odnawia się co miesiąc." },
];

describe("wyszukiwarka", () => {
  it("znajduje pozycję po frazie z tytułu bez względu na polskie znaki", () => assert.equal(search(index, "glosem")[0].path, "/help/ai/praca-glosem"));
  it("wymaga wszystkich słów zapytania", () => assert.deepEqual(search(index, "praca mikrofon").map((entry) => entry.path), ["/help/ai/praca-glosem"]));
  it("tytuł ma pierwszeństwo przed treścią", () => assert.equal(search(index, "praca")[0].path, "/help/ai/praca-glosem"));
  it("zwraca pustą listę dla pustego zapytania i braku trafień", () => {
    assert.deepEqual(search(index, "  "), []);
    assert.deepEqual(search(index, "zzzz"), []);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
