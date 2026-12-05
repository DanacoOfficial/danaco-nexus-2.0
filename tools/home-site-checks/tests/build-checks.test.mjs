// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/tests/build-checks.test.mjs
// Responsibility:   Implements build-checks.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import { FOOTER, SITE_URLS, createWorkspace, page, products, runCheck, seller, sitemapFiles } from "./workspace.mjs";

const created = [];
afterEach(() => created.splice(0).forEach((workspace) => workspace.remove()));
const workspace = (options) => {
  const item = createWorkspace(options);
  created.push(item);
  return item;
};
const ctaLink = (query) => `<a href="https://home.danaco-nexus.pl/api/home/v1/auth/login?${query}">Załóż konto</a>`;

describe("prices-consistent", () => {
  it("przepuszcza strony bez kwot", () => assert.equal(runCheck("prices.mjs", workspace()).code, 0));
  it("odrzuca kwotę spoza cennika", () => {
    const w = workspace({ production: { "cennik.html": page("<p>Plan od 49 zł miesięcznie</p>") } });
    assert.equal(runCheck("prices.mjs", w).code, 1);
  });
  it("przepuszcza kwotę z cennika", () => {
    const w = workspace({ production: { "cennik.html": page("<p>Plan od 49 zł miesięcznie</p>") }, extra: { "apps/home-site/inputs/pricing.json": { premium: { plans: [{ code: "personal", price: 49 }] } } } });
    assert.equal(runCheck("prices.mjs", w).code, 0);
  });
  it("odrzuca cenę oferty w danych strukturalnych spoza cennika", () => {
    const ld = `<script type="application/ld+json">{"@type":"Offer","price":"99"}</script>`;
    assert.equal(runCheck("prices.mjs", workspace({ production: { "index.html": page("<p>Treść.</p>", { head: ld }) } })).code, 1);
  });
  it("odrzuca plan wewnętrzny widoczny w HTML", () => {
    const pricing = { premium: { plans: [{ code: "internal-plan", name: "Plan Wewnętrzny", internal: true }] } };
    const w = workspace({ production: { "index.html": page("<p>Plan Wewnętrzny jest tutaj.</p>") }, extra: { "apps/home-site/inputs/pricing.json": pricing } });
    assert.equal(runCheck("prices.mjs", w).code, 1);
  });
  it("odrzuca cennik zastępczy na push do main", () => {
    const sum = "0".repeat(64);
    const w = workspace({ extra: { "apps/home-site/inputs/pricing.json": "{}", "apps/home-site/inputs/pricing.source.json": { component: "stub", sha256: sum } } });
    assert.equal(runCheck("prices.mjs", w, [], { GITHUB_EVENT_NAME: "push" }).code, 1);
  });
});

describe("reserved-routes", () => {
  it("przepuszcza strony poza trasami zarezerwowanymi", () => assert.equal(runCheck("routes.mjs", workspace({ production: { "apps/mail.html": page() } })).code, 0));
  it("odrzuca stronę pod identyfikatorem aplikacji", () => assert.equal(runCheck("routes.mjs", workspace({ production: { "mail.html": page() } })).code, 1));
  it("odrzuca plik pod prefiksem trasy", () => assert.equal(runCheck("routes.mjs", workspace({ production: { "oauth/start.html": page() } })).code, 1));
  it("odrzuca plik pod /icons/", () => assert.equal(runCheck("routes.mjs", workspace({ production: { "icons/sprite.svg": "<svg></svg>" } })).code, 1));
  it("odrzuca listę bez wiersza dla identyfikatora", () => {
    const routes = { version: 1, routes: [{ path: "/mail", match: "exact-and-prefix", owner: "mail" }] };
    assert.equal(runCheck("routes.mjs", workspace({ extra: { "contracts/schemas/home-site/reserved-routes.json": routes } })).code, 1);
  });
});

describe("cta-parameters", () => {
  const check = (link) => runCheck("cta.mjs", workspace({ production: { "index.html": page(link) } }));
  it("przepuszcza rejestrację z poprawnymi parametrami", () => assert.equal(check(ctaLink("screen=register&plan=free&app=mail&source=witryna-aplikacje-mail")).code, 0));
  it("odrzuca dawne nazwy parametrów", () => assert.equal(check(ctaLink("screen=register&plan=free&aplikacja=mail&source=witryna-x")).code, 1));
  it("odrzuca aplikację spoza rejestru", () => assert.equal(check(ctaLink("screen=register&plan=free&app=nieznana&source=witryna-x")).code, 1));
  it("odrzuca tier przy planie free", () => assert.equal(check(ctaLink("screen=register&plan=free&tier=personal&source=witryna-x")).code, 1));
  it("odrzuca rejestrację bez source", () => assert.equal(check(ctaLink("screen=register&plan=free")).code, 1));
  it("odrzuca odsyłacz do ekranu /zaloguj", () => assert.equal(check('<a href="/zaloguj">Zaloguj się</a>').code, 1));
});

describe("addresses-covered", () => {
  const siteUrls = (value) => ({ "apps/home-site/dist/site-urls.json": value });
  const pages = sitemapFiles();
  it("przepuszcza pełną mapę adresów", () => assert.equal(runCheck("addresses.mjs", workspace({ production: pages, extra: siteUrls(SITE_URLS) })).code, 0));
  it("odrzuca brak pliku site-urls.json", () => assert.equal(runCheck("addresses.mjs", workspace({ production: pages })).code, 1));
  it("odrzuca duplikat dawnego adresu", () => {
    const duplicated = { addresses: [...SITE_URLS.addresses, { address: "/apps", previous: ["/portal"] }] };
    assert.equal(runCheck("addresses.mjs", workspace({ production: pages, extra: siteUrls(duplicated) })).code, 1);
  });
  it("odrzuca stronę stałą bez wpisu", () => {
    const missing = { addresses: SITE_URLS.addresses.filter((entry) => entry.address !== "/contact") };
    assert.equal(runCheck("addresses.mjs", workspace({ production: pages, extra: siteUrls(missing) })).code, 1);
  });
});

describe("html", () => {
  it("przepuszcza poprawny dokument", () => assert.equal(runCheck("html-valid.mjs", workspace()).code, 0));
  it("odrzuca błąd składni", () => assert.equal(runCheck("html-valid.mjs", workspace({ production: { "index.html": page('<div id="a"></div><div id="a"></div></section>') } })).code, 1));
});

describe("links", () => {
  const links = (body, extra = {}) => runCheck("links.mjs", workspace({ production: { "index.html": page(body), "contact.html": page('<h1 id="mail">Poczta</h1>'), ...extra } }));
  it("przepuszcza istniejące odnośniki i kotwice", () => assert.equal(links('<a href="/contact#mail">Kontakt</a>').code, 0));
  it("odrzuca martwy odnośnik", () => assert.equal(links('<a href="/nie-ma">Brak</a>').code, 1));
  it("odrzuca brakującą kotwicę", () => assert.equal(links('<a href="/contact#brak">Brak</a>').code, 1));
  it("odrzuca adres mapy witryny bez strony", () => {
    const sitemap = '<urlset><url><loc>https://danaco-nexus.pl/nie-ma</loc></url></urlset>';
    assert.equal(links("<p>Treść.</p>", { "sitemap.xml": sitemap }).code, 1);
  });
});

describe("external-links", () => {
  it("przepuszcza stronę bez odnośników zewnętrznych", () => assert.equal(runCheck("external-links.mjs", workspace()).code, 0));
  it("odrzuca nieosiągalny odnośnik zewnętrzny", () => assert.equal(runCheck("external-links.mjs", workspace({ production: { "index.html": page('<a href="http://127.0.0.1:9/">Zewnętrzny</a>') } })).code, 1));
});

describe("free-without-ai", () => {
  const check = (body) => runCheck("free-without-ai.mjs", workspace({ production: { "index.html": page(body) } }));
  it("przepuszcza stronę bez słów o AI", () => assert.equal(check("<p>Poczta i kalendarz.</p>").code, 0));
  it("odrzuca słowo o asystencie poza ramką premium", () => assert.equal(check("<p>Nasz asystent pomaga.</p>").code, 1));
  it("przepuszcza słowo o Agencie wewnątrz [data-premium]", () => assert.equal(check('<section data-premium><p>Agent Nexus pomaga.</p></section>').code, 0));
  it("odrzuca zakazane słowo w treści produkty", () => {
    const content = products();
    content.apps[0].description += " Asystent AI pomaga.";
    assert.equal(runCheck("free-without-ai.mjs", workspace({ data: { "products.json": content } })).code, 1);
  });
});

describe("footer-without-address", () => {
  const check = (footer) => runCheck("footer.mjs", workspace({ production: { "index.html": page("<p>Treść.</p>", { footer }) } }));
  it("przepuszcza stopkę z oznaczeniami rejestrowymi", () => assert.equal(check(FOOTER).code, 0));
  it("odrzuca ulicę siedziby w stopce", () => assert.equal(check(FOOTER.replace("</p>", ` ${seller.street}</p>`)).code, 1));
  it("odrzuca kod pocztowy w stopce", () => assert.equal(check(FOOTER.replace("</p>", " 43-400</p>")).code, 1));
  it("odrzuca stopkę bez NIP", () => assert.equal(check(FOOTER.replace(`NIP ${seller.nip}`, "")).code, 1));
});

describe("no-placeholders", () => {
  const check = (body) => runCheck("placeholders.mjs", workspace({ production: { "index.html": page(body) } }));
  it("przepuszcza zwykły tekst", () => assert.equal(check("<p>Poczta i kalendarz.</p>").code, 0));
  it("odrzuca lorem ipsum", () => assert.equal(check("<p>Lorem ipsum dolor.</p>").code, 1));
  it("odrzuca notatkę TODO", () => assert.equal(check("<p>TODO opis</p>").code, 1));
  it("odrzuca nazwę pliku w treści", () => assert.equal(check("<p>Zobacz products.json</p>").code, 1));
});

describe("two-builds", () => {
  const withBodies = (production, staging) => workspace({ production: { "index.html": page(production), "sitemap.xml": "<urlset></urlset>" }, staging: { "index.html": page(staging), "sitemap.xml": "<urlset></urlset>" } });
  it("przepuszcza różnice tylko w adresach", () => assert.equal(runCheck("two-builds.mjs", withBodies('<a href="https://danaco-nexus.pl/x">x</a>', '<a href="https://website.staging.danaco-nexus.pl/x">x</a>')).code, 0));
  it("odrzuca różnicę w treści", () => assert.equal(runCheck("two-builds.mjs", withBodies("<p>Jeden.</p>", "<p>Dwa.</p>")).code, 1));
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
