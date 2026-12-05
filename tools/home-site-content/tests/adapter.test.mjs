// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-content/tests/adapter.test.mjs
// Responsibility:   Implements adapter.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import Ajv2020 from "ajv/dist/2020.js";
import { convertV1ToV2, rewriteLegacyPaths } from "../adapter.mjs";
import { readJson, root } from "../../home-site-checks/shared.mjs";
import { join } from "node:path";

const schema = readJson(join(root, "apps/home-site/src/data/content.schema.json"));
const snapshot = readJson(join(root, "apps/home-site/src/data/portal-content-v1.json"));
const entry = (overrides = {}) => ({ id: "a1", kind: "blog", slug: "wpis", title: "Wpis", excerpt: "Zajawka", author: "", tags: [], status: "published", body: "Treść", seo: {}, created_at: "2026-09-01T10:00:00+00:00", updated_at: "2026-09-02T10:00:00+00:00", published_at: "2026-09-01T12:00:00+00:00", ...overrides });
const exportV1 = (kinds) => ({ version: 1, kinds: { blog: [], knowledge: [], documentation: [], page: [], ...kinds } });

describe("adapter eksportu wersji 1 na 2", () => {
  const validate = new Ajv2020({ allErrors: true, strict: true }).compile(schema);

  it("daje plik zgodny ze schematem dla dzisiejszej migawki portalu i obejmuje każdą pozycję", () => {
    const result = convertV1ToV2(snapshot, "2026-10-01T00:00:00Z");
    assert.equal(validate(result), true, JSON.stringify(validate.errors));
    const expected = Object.values(snapshot.kinds).flat().length;
    assert.equal(result.items.length, expected);
  });

  it("zachowuje identyfikator wpisu bloga i zapisuje jego dawny adres", () => {
    const [item] = convertV1ToV2(exportV1({ blog: [entry()] })).items;
    assert.equal(item.id, "a1");
    assert.deepEqual(item.former_urls, ["/portal/blog/wpis"]);
  });

  it("przypisuje dokumentację portalu do pomocy Nexus AI", () => {
    const [item] = convertV1ToV2(exportV1({ documentation: [entry({ kind: "documentation", slug: "start" })] })).items;
    assert.deepEqual([item.kind, item.app, item.former_urls[0]], ["help", "ai", "/portal/dokumentacja/start"]);
  });

  it("zapisuje dawny adres strony jako /portal/s/<adres>", () => {
    const [item] = convertV1ToV2(exportV1({ page: [entry({ kind: "page", slug: "o-nas" })] })).items;
    assert.equal(item.former_urls[0], "/portal/s/o-nas");
  });

  it("pomija pozycje nieopublikowane", () => {
    assert.equal(convertV1ToV2(exportV1({ blog: [entry({ status: "szkic" })] })).items.length, 0);
  });

  it("odrzuca inną wersję eksportu", () => {
    assert.throws(() => convertV1ToV2({ version: 3 }), /wersji 1/);
  });

  it("schemat odrzuca artykuł pomocy bez aplikacji", () => {
    const result = convertV1ToV2(exportV1({ documentation: [entry({ kind: "documentation" })] }));
    result.items[0].app = null;
    assert.equal(validate(result), false);
  });

  it("zamienia dawne adresy portalu w treści na adresy witryny", () => {
    assert.equal(rewriteLegacyPaths("Otwórz /portal/narzedzia i /portal/dokumentacja/start oraz /portal/blog."), "Otwórz /premium/agent/tools i /help/ai/start oraz /blog.");
    assert.equal(rewriteLegacyPaths("/portal/cennik, /portal/s/o-nas"), "/cennik, /pages/o-nas");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
