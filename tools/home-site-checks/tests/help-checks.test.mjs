// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/tests/help-checks.test.mjs
// Responsibility:   Implements help-checks.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import { createWorkspace, page, runCheck } from "./workspace.mjs";

const created = [];
afterEach(() => created.splice(0).forEach((workspace) => workspace.remove()));
const workspace = (options) => {
  const item = createWorkspace(options);
  created.push(item);
  return item;
};

const without = (files, name) => Object.fromEntries(Object.entries(files).filter(([key]) => key !== name));
const item = (overrides = {}) => ({ kind: "blog", app: null, slug: "wpis", title: "Wpis", seo: {}, former_urls: [], ...overrides });
const base = { "help.html": page(), "help/search.html": page(), "help/search-index.json": "[]", "wiedza.html": page(), "blog.html": page(), "blog/atom.xml": "<feed/>", "blog/rss.xml": "<rss/>" };
const inputs = (items, types = [{ type: "validation-failed" }]) => ({ "apps/home-site/inputs/content.json": { version: 2, items }, "apps/home-site/inputs/problems.json": { types } });

describe("content-pages", () => {
  const files = { ...base, "blog/wpis.html": page(), "help/ai.html": page(), "help/ai/start.html": page(), "problemy/walidacja.html": page() };
  const items = [item(), item({ kind: "pomoc", app: "ai", slug: "start" })];
  it("przepuszcza komplet stron", () => assert.equal(runCheck("content-pages.mjs", workspace({ production: files, extra: inputs(items) })).code, 0));
  it("odrzuca pozycję bez strony", () => {
    const rest = without(files, "blog/wpis.html");
    assert.equal(runCheck("content-pages.mjs", workspace({ production: rest, extra: inputs(items) })).code, 1);
  });
  it("odrzuca różną liczbę stron problemów i typów", () => {
    assert.equal(runCheck("content-pages.mjs", workspace({ production: files, extra: inputs(items, [{ type: "validation-failed" }, { type: "conflict" }]) })).code, 1);
  });
  it("odrzuca brak kategorii pomocy aplikacji", () => {
    const rest = without(files, "help/ai.html");
    assert.equal(runCheck("content-pages.mjs", workspace({ production: rest, extra: inputs(items) })).code, 1);
  });
});

const atom = (entry, header = "") => `<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>T</title><id>https://danaco-nexus.pl/portal/blog</id><link rel="self" href="https://danaco-nexus.pl/blog/atom.xml"/><updated>2026-09-28T10:00:00Z</updated><author><name>N</name></author>${header}${entry}</feed>`;
const atomEntry = (id = "https://danaco-nexus.pl/portal/blog/wpis", updated = "2026-09-28T10:00:00Z") => `<entry><title>Wpis</title><id>${id}</id><link rel="alternate" href="https://danaco-nexus.pl/blog/wpis"/><updated>${updated}</updated></entry>`;
const rss = (guid = "https://danaco-nexus.pl/portal/blog/wpis") => `<?xml version="1.0"?><rss version="2.0"><channel><title>T</title><link>https://danaco-nexus.pl/blog</link><description>O</description><item><title>Wpis</title><guid isPermaLink="false">${guid}</guid></item></channel></rss>`;

describe("feeds-valid", () => {
  const run = (atomXml, rssXml, items = [item()]) => runCheck("feeds.mjs", workspace({ production: { "blog/atom.xml": atomXml, "blog/rss.xml": rssXml }, extra: inputs(items) }));
  it("przepuszcza poprawne kanały o tych samych identyfikatorach", () => assert.equal(run(atom(atomEntry()), rss()).code, 0));
  it("odrzuca niepoprawną składnię XML", () => assert.equal(run("<feed", rss()).code, 1));
  it("odrzuca wpis z datą spoza RFC 3339", () => assert.equal(run(atom(atomEntry(undefined, "wczoraj")), rss()).code, 1));
  it("odrzuca powtórzony identyfikator wpisu", () => assert.equal(run(atom(atomEntry() + atomEntry()), rss(), [item(), item()]).code, 1));
  it("odrzuca kanały z różnymi identyfikatorami", () => assert.equal(run(atom(atomEntry()), rss("urn:uuid:1")).code, 1));
  it("odrzuca wpis bloga bez odpowiednika w kanale", () => assert.equal(run(atom(atomEntry()), rss(), [item(), item({ slug: "drugi" })]).code, 1));
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
