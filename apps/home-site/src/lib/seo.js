// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/seo.js
// Responsibility:   Implements seo.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import site from "../data/site.json" with { type: "json" };
import { SITE_URL } from "./stage.js";
import { absoluteUrl } from "./urls.js";

export const ORGANIZATION_ID = site.producer.id;
const BRAND_ID = `${SITE_URL}/#brand`;

export const imageUrl = (path) => (path.startsWith("http") ? path : absoluteUrl(path));

/** Tytuł dokumentu: nazwa marki jest dopisywana tylko wtedy, gdy tytuł jej jeszcze nie zawiera. */
export const documentTitle = (title) => (title.includes(site.name) ? title : `${title} | ${site.name}`);

const organization = () => ({
  "@type": "Organization",
  "@id": ORGANIZATION_ID,
  name: site.producer.shortName,
  legalName: site.producer.name,
  url: site.producer.url,
  email: site.mail,
  logo: { "@type": "ImageObject", url: imageUrl(site.producer.logo.path), width: site.producer.logo.width, height: site.producer.logo.height },
  brand: { "@type": "Brand", "@id": BRAND_ID, name: site.name, url: `${SITE_URL}/` },
});

const webSite = () => ({
  "@type": "WebSite",
  "@id": `${SITE_URL}/#website`,
  name: site.name,
  url: `${SITE_URL}/`,
  inLanguage: site.language,
  publisher: { "@id": ORGANIZATION_ID },
});

/** Funkcja zwraca okruszki: [{ name, path }] od strony głównej. */
export const breadcrumbs = (items) => ({
  "@type": "BreadcrumbList",
  itemListElement: items.map((item, index) => ({ "@type": "ListItem", position: index + 1, name: item.name, item: absoluteUrl(item.path) })),
});

/** Funkcja zwraca FAQPage tylko z pytań widocznych na stronie. */
export const faqPage = (questions) => ({
  "@type": "FAQPage",
  mainEntity: questions.map((q) => ({ "@type": "Question", name: q.question, acceptedAnswer: { "@type": "Answer", text: q.answer } })),
});

export const softwareApplication = ({ entry, path }) => ({
  "@type": "SoftwareApplication",
  "@id": `${absoluteUrl(path)}#application`,
  name: entry.name,
  url: absoluteUrl(path),
  description: entry.description,
  applicationCategory: "UtilitiesApplication",
  operatingSystem: entry.platformLabels.join(", "),
  inLanguage: site.language,
  publisher: { "@id": ORGANIZATION_ID },
  offers: { "@type": "Offer", price: "0", priceCurrency: "PLN" },
});

/** Usługa Premium jako aplikacja; oferta z ceną dojdzie z cennika (nexus-billing). */
export const premiumService = ({ entry, path }) => ({
  "@type": "SoftwareApplication",
  "@id": `${absoluteUrl(path)}#application`,
  name: entry.name,
  url: absoluteUrl(path),
  description: entry.description,
  applicationCategory: "BusinessApplication",
  operatingSystem: entry.platformLabels.join(", "),
  inLanguage: site.language,
  publisher: { "@id": ORGANIZATION_ID },
});

export const premiumProduct = ({ name, description, path }) => ({
  "@type": "Product",
  "@id": `${absoluteUrl(path)}#product`,
  name,
  description,
  url: absoluteUrl(path),
  brand: { "@id": BRAND_ID },
});

/** Funkcja zwraca listę elementów: [{ name, path }]. */
export const itemList = (items) => ({
  "@type": "ItemList",
  itemListElement: items.map((item, index) => ({ "@type": "ListItem", position: index + 1, name: item.name, url: absoluteUrl(item.path) })),
});

/** Funkcja zwraca graf JSON-LD strony: spółkę i serwis zawsze, do tego elementy strony. */
export const graph = (items = []) => ({ "@context": "https://schema.org", "@graph": [organization(), webSite(), ...items] });

const META_DESCRIPTION_MAX = 160;

/** Funkcja zwraca opis do meta description: najwyżej 160 znaków, cięty na granicy słowa. */
export function metaDescription(text) {
  const clean = text.replace(/\s+/g, " ").trim();
  if (clean.length <= META_DESCRIPTION_MAX) return clean;
  const cut = clean.slice(0, META_DESCRIPTION_MAX - 1);
  return `${cut.slice(0, cut.lastIndexOf(" ")).replace(/[\s,;:.\u2013\u2014-]+$/, "")}…`;
}

const ARTICLE_TYPES = { pomoc: "TechArticle", knowledge: "Article", blog: "BlogPosting", page: "WebPage" };

/** Graf strony pozycji treści: typ według rodzaju (architektura witryny, rozdział „Mapa stron”). */
export const contentItem = (entry) => ({
  "@type": ARTICLE_TYPES[entry.kind],
  "@id": `${absoluteUrl(entry.path)}#content`,
  headline: entry.title,
  description: entry.excerpt,
  url: absoluteUrl(entry.path),
  inLanguage: site.language,
  mainEntityOfPage: absoluteUrl(entry.path),
  publisher: { "@id": ORGANIZATION_ID },
  ...(entry.kind === "page" ? {} : { datePublished: entry.publishedAt, dateModified: entry.updatedAt }),
  ...(entry.author ? { author: { "@type": "Person", name: entry.author } } : {}),
  ...(entry.tags.length ? { keywords: entry.tags.join(", ") } : {}),
});

/** Funkcja zwraca stronę listy: CollectionPage albo Blog, z odsyłaczami do pozycji. */
export const collectionPage = ({ type = "CollectionPage", name, path, items }) => ({
  "@type": type,
  name,
  url: absoluteUrl(path),
  inLanguage: site.language,
  hasPart: items.map((entry) => ({ "@type": ARTICLE_TYPES[entry.kind], headline: entry.title, url: absoluteUrl(entry.path) })),
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
