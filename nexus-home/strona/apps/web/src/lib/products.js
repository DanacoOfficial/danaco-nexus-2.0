// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import products from "../data/products.json" with { type: "json" };
import aliases from "../data/icon-aliases.json" with { type: "json" };
import agentTools from "../data/agent-tools.json" with { type: "json" };

export const PLATFORM_LABELS = { web: "Przeglądarka", linux: "Linux", windows: "Windows", android: "Android", ios: "iOS", macos: "macOS" };

export const areas = [...products.obszary].sort((a, b) => a.kolejnosc - b.kolejnosc);
export const homePage = products.strony.glowna;
export const appsPage = products.strony.aplikacje;
export const premiumSection = products.premium;
export const premiumPage = products.premium.strona;
export const agentPage = products.premium.agentStrona;
export const aiPage = products.premium.aiStrona;
export const toolsPage = products.premium.narzedziaStrona;
export const toolCatalog = agentTools;
export const home = decorate(products.home);
export const freeApps = [...products.aplikacje].sort((a, b) => a.kolejnosc - b.kolejnosc).map(decorate);

function decorate(entry) {
  const name = entry.nazwa ?? `Nexus ${entry.id.charAt(0).toUpperCase()}${entry.id.slice(1)}`;
  return { ...entry, name, platformLabels: (entry.platformy ?? []).map((id) => PLATFORM_LABELS[id] ?? id) };
}

export const premiumServices = [...products.premium.uslugi].sort((a, b) => a.kolejnosc - b.kolejnosc).map(decorate);

export const findEntry = (id) => (id === home.id ? home : freeApps.find((entry) => entry.id === id) ?? premiumServices.find((entry) => entry.id === id));
export const entryPath = (entry) => {
  if (entry.id === home.id) return "/nexus-home";
  return entry.rodzaj === "premium" ? `/premium/${entry.id}` : `/aplikacje/${entry.id}`;
};
export const appsInArea = (code) => freeApps.filter((entry) => entry.obszar === code);

/** Identyfikator symbolu w sprite ikon: nazwa z treści albo jej zamiennik z icon-aliases.json. */
export const iconId = (name) => `nx-icon-${aliases[name] ?? name}`;
