// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/tests/legal.test.mjs
// Responsibility:   Implements legal.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";
import { renderBody } from "../../../apps/home-site/src/lib/markdown.js";

const read = (path) => JSON.parse(readFileSync(new URL(`../../../apps/home-site/src/data/${path}`, import.meta.url), "utf8"));
const legal = read("legal-content.json");
const sitemap = read("sitemap.json");

describe("renderBody", () => {
  it("zamienia znaki HTML na tekst", () => assert.equal(renderBody("a <b> & \"c\""), "<p>a &lt;b&gt; &amp; &quot;c&quot;</p>"));
  it("renderuje pogrubienie i kod", () => assert.equal(renderBody("**ważne** i `kod`"), "<p><strong>ważne</strong> i <code>kod</code></p>"));
  it("renderuje listę punktowaną", () => assert.equal(renderBody("- jeden\n- dwa"), "<ul><li>jeden</li><li>dwa</li></ul>"));
  it("renderuje tabelę z nagłówkiem", () => {
    const html = renderBody("| A | B |\n|---|---|\n| 1 | 2 |");
    assert.match(html, /<th scope="col">A<\/th><th scope="col">B<\/th>/);
    assert.match(html, /<td>1<\/td><td>2<\/td>/);
  });
  it("rozdziela akapity pustym wierszem", () => assert.equal(renderBody("a\n\nb"), "<p>a</p>\n<p>b</p>"));
});

describe("legal-content.json", () => {
  it("ma dokument dla każdej strony prawnej z mapy witryny", () => {
    for (const entry of sitemap.legal) assert.ok(legal.documents.some((document) => document.document === entry.document), entry.document);
  });
  it("każdy dokument ma wersję, datę RRRR-MM-DD i sekcje o niepowtarzalnych identyfikatorach", () => {
    for (const document of legal.documents) {
      assert.match(document.effective_from, /^\d{4}-\d{2}-\d{2}$/);
      assert.ok(document.version && document.content.length > 0);
      const ids = document.content.map((section) => section.id);
      assert.equal(new Set(ids).size, ids.length, document.document);
      for (const section of document.content) assert.ok(section.title && section.body, `${document.document}/${section.id}`);
    }
  });
  it("nie zawiera adresów URL zależnych od środowiska", () => assert.doesNotMatch(JSON.stringify(legal), /https?:\/\/danaco-nexus\.pl/));
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
