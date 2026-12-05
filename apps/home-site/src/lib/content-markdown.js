// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/content-markdown.js
// Responsibility:   Implements content-markdown.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Markdown treści (pomoc, wiedza, blog, strony) na HTML: marked (GFM) i sanitize-html.
//
// Treść pisze redakcja w module pomocy, ale witryna i tak przepuszcza wynik przez listę dozwolonych znaczników.
// Nagłówki dostają kotwice bez polskich znaków, a tabele opakowanie przewijane w poziomie na wąskim ekranie.
import { Marked } from "marked";
import sanitizeHtml from "sanitize-html";
import production from "../data/urls.production.json" with { type: "json" };
import staging from "../data/urls.staging.json" with { type: "json" };
import { SITE_URL, urls } from "./stage.js";

const POLISH_LETTERS = { ą: "a", ć: "c", ę: "e", ł: "l", ń: "n", ó: "o", ś: "s", ź: "z", ż: "z" };

/** Funkcja zwraca kotwicę z tekstu nagłówka: małe litery bez polskich znaków, słowa łączone myślnikiem. */
export function anchor(text) {
  return text
    .toLowerCase()
    .replace(/[ąćęłńóśźż]/g, (letter) => POLISH_LETTERS[letter])
    .normalize("NFKD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/<[^>]+>/g, "")
    .replace(/&[a-z]+;/g, " ")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
}

const stripTags = (html) => html.replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#39;/g, "'").trim();

function createParser(headings, usedAnchors) {
  return new Marked({
    gfm: true,
    breaks: false,
    renderer: {
      heading({ tokens, depth }) {
        const html = this.parser.parseInline(tokens);
        const text = stripTags(html);
        const base = anchor(text) || "section";
        let id = base;
        for (let n = 2; usedAnchors.has(id); n += 1) id = `${base}-${n}`;
        usedAnchors.add(id);
        // Nagłówek strony (h1) stoi w układzie, treść zaczyna się od h2.
        const level = Math.min(6, Math.max(2, depth));
        if (level === 2) headings.push({ id, text });
        return `<h${level} id="${id}">${html}</h${level}>\n`;
      },
    },
  });
}

const siteHost = new URL(urls.site).host.replace(/^www\./, "");
const isExternal = (href) => /^https?:\/\//.test(href ?? "") && new URL(href).host.replace(/^www\./, "") !== siteHost;

const SANITIZE_OPTIONS = {
  allowedTags: [
    "h2", "h3", "h4", "h5", "h6", "p", "br", "hr", "ul", "ol", "li", "strong", "em", "b", "i", "del", "sup", "sub",
    "code", "pre", "blockquote", "a", "table", "thead", "tbody", "tr", "th", "td", "img", "div", "span",
  ],
  allowedAttributes: {
    a: ["href", "title", "rel"],
    img: ["src", "alt", "title", "width", "height", "loading", "decoding"],
    th: ["align", "colspan", "rowspan", "scope"],
    td: ["align", "colspan", "rowspan"],
    h2: ["id"], h3: ["id"], h4: ["id"], h5: ["id"], h6: ["id"],
    div: ["class", "tabindex"],
    code: ["class"],
    ol: ["start"],
  },
  allowedClasses: { div: ["table-scroll"], code: [/^language-[a-z0-9-]+$/] },
  allowedSchemes: ["http", "https", "mailto", "tel"],
  allowProtocolRelative: false,
  transformTags: {
    img: (tagName, attribs) => ({ tagName, attribs: { ...attribs, loading: "lazy", decoding: "async" } }),
    a: (tagName, attribs) => ({ tagName, attribs: isExternal(attribs.href) ? { ...attribs, rel: "noopener" } : attribs }),
    th: (tagName, attribs) => ({ tagName, attribs: { scope: "col", ...attribs } }),
  },
};

const OWN_ORIGINS = [production.site, staging.site].map((site) => site.replace(/\/+$/, ""));

/** Adresy witryny we wszystkich wariantach w treści zamieniane na adres budowanego wariantu: dwie budowy różnią się tylko adresami z urls.<stage>.json. */
export const localizeOwnUrls = (markdown) => OWN_ORIGINS.reduce((text, origin) => text.split(origin).join(SITE_URL), markdown);

/** Funkcja zamienia Markdown na bezpieczny HTML oraz spis nagłówków drugiego stopnia (do spisu treści strony). */
export function renderMarkdown(markdown) {
  const headings = [];
  const raw = createParser(headings, new Set()).parse(markdown ?? "");
  // Opakowanie tabeli przyjmuje fokus, żeby dało się ją przewinąć klawiaturą.
  const wrapped = raw.replace(/<table>/g, '<div class="table-scroll" tabindex="0"><table>').replace(/<\/table>/g, "</table></div>");
  return { html: sanitizeHtml(wrapped, SANITIZE_OPTIONS), headings };
}

/** Funkcja zwraca czysty tekst z Markdown dla opisów, liczby słów i indeksu wyszukiwarki. */
export function plainText(markdown) {
  return stripTags(new Marked({ gfm: true }).parse(markdown ?? "")).replace(/\s+/g, " ").trim();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
