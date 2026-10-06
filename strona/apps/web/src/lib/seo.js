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

/** Okruszki: [{ name, path }] od strony głównej. */
export const breadcrumbs = (items) => ({
  "@type": "BreadcrumbList",
  itemListElement: items.map((item, index) => ({ "@type": "ListItem", position: index + 1, name: item.name, item: absoluteUrl(item.path) })),
});

/** FAQPage tylko z pytań widocznych na stronie. */
export const faqPage = (questions) => ({
  "@type": "FAQPage",
  mainEntity: questions.map((q) => ({ "@type": "Question", name: q.pytanie, acceptedAnswer: { "@type": "Answer", text: q.odpowiedz } })),
});

export const softwareApplication = ({ entry, path }) => ({
  "@type": "SoftwareApplication",
  "@id": `${absoluteUrl(path)}#application`,
  name: entry.name,
  url: absoluteUrl(path),
  description: entry.opis,
  applicationCategory: "UtilitiesApplication",
  operatingSystem: entry.platformLabels.join(", "),
  inLanguage: site.language,
  publisher: { "@id": ORGANIZATION_ID },
  offers: { "@type": "Offer", price: "0", priceCurrency: "PLN" },
});

/** Graf JSON-LD strony: spółka i serwis zawsze, do tego elementy strony. */
export const graph = (items = []) => ({ "@context": "https://schema.org", "@graph": [organization(), webSite(), ...items] });
