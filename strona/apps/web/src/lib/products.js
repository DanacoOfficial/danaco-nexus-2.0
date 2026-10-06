import products from "../data/products.json" with { type: "json" };
import aliases from "../data/icon-aliases.json" with { type: "json" };

export const PLATFORM_LABELS = { web: "Przeglądarka", linux: "Linux", windows: "Windows", android: "Android", ios: "iOS", macos: "macOS" };

export const areas = [...products.obszary].sort((a, b) => a.kolejnosc - b.kolejnosc);
export const homePage = products.strony.glowna;
export const appsPage = products.strony.aplikacje;
export const premiumSection = products.premium;
export const home = decorate(products.home);
export const freeApps = [...products.aplikacje].sort((a, b) => a.kolejnosc - b.kolejnosc).map(decorate);

function decorate(entry) {
  const name = `Nexus ${entry.id.charAt(0).toUpperCase()}${entry.id.slice(1)}`;
  return { ...entry, name, platformLabels: (entry.platformy ?? []).map((id) => PLATFORM_LABELS[id] ?? id) };
}

export const findEntry = (id) => (id === home.id ? home : freeApps.find((entry) => entry.id === id));
export const entryPath = (entry) => (entry.id === home.id ? "/nexus-home" : `/aplikacje/${entry.id}`);
export const appsInArea = (code) => freeApps.filter((entry) => entry.obszar === code);

/** Identyfikator symbolu w sprite ikon: nazwa z treści albo jej zamiennik z icon-aliases.json. */
export const iconId = (name) => `nx-icon-${aliases[name] ?? name}`;
