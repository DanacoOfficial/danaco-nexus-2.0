import content from "../data/legal-content.json" with { type: "json" };
import sitemap from "../data/sitemap.json" with { type: "json" };

/** Dokument prawny o danym identyfikatorze (privacy, terms, cookies). */
export function findDocument(id) {
  const document = content.documents.find((entry) => entry.document === id);
  if (!document) throw new Error(`Brak dokumentu prawnego: ${id}`);
  return document;
}

export const legalLinks = sitemap.legal;

/** Data w zapisie „28 września 2026”. */
export const formatDate = (isoDate) => new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(`${isoDate}T00:00:00Z`));
