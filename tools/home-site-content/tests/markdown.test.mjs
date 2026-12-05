// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-content/tests/markdown.test.mjs
// Responsibility:   Implements markdown.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderMarkdown, anchor, plainText } from "../../../apps/home-site/src/lib/content-markdown.js";

describe("render Markdown", () => {
  it("usuwa skrypty i atrybuty zdarzeń", () => {
    const { html } = renderMarkdown("## Tytuł\n\n<script>alert(1)</script>\n\n<img src=\"/a.png\" onerror=\"x()\">");
    assert.ok(!html.includes("<script"));
    assert.ok(!html.includes("onerror"));
  });

  it("nadaje kotwice bez polskich znaków i zbiera spis nagłówków drugiego stopnia", () => {
    const { html, headings } = renderMarkdown("## Zażółć gęślą\n\n## Zażółć gęślą\n\n### Niżej");
    assert.deepEqual(headings.map((heading) => heading.id), ["zazolc-gesla", "zazolc-gesla-2"]);
    assert.match(html, /<h3 id="nizej">/);
  });

  it("nie używa nagłówka pierwszego stopnia w treści", () => {
    assert.match(renderMarkdown("# Tytuł").html, /<h2 /);
  });

  it("zewnętrzny odsyłacz dostaje rel=noopener, a odsyłacz do witryny nie", () => {
    const { html } = renderMarkdown("[a](https://example.org/x) [b](https://danaco-nexus.pl/cennik)");
    assert.match(html, /<a href="https:\/\/example.org\/x" rel="noopener">/);
    assert.match(html, /<a href="https:\/\/danaco-nexus.pl\/cennik">/);
  });

  it("tabela dostaje przewijane opakowanie z fokusem", () => {
    assert.match(renderMarkdown("| a | b |\n|---|---|\n| 1 | 2 |").html, /<div class="table-scroll" tabindex="0"><table>/);
  });

  it("anchor i plainText", () => {
    assert.equal(anchor("Łódź — w maju!"), "lodz-w-maju");
    assert.equal(plainText("**Tekst** z [odsyłaczem](/x)"), "Tekst z odsyłaczem");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
