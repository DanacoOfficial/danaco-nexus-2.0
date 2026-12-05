// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/products.js
// Responsibility:   Implements products.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import products from "../data/products.json" with { type: "json" };
import aliases from "../data/icon-aliases.json" with { type: "json" };
import agentTools from "../data/agent-tools.json" with { type: "json" };

export const PLATFORM_LABELS = { web: "Przeglądarka", linux: "Linux", windows: "Windows", android: "Android", ios: "iOS", macos: "macOS" };

export const areas = [...products.areas].sort((a, b) => a.order - b.order);
export const homePage = products.pages.main;
export const appsPage = products.pages.apps;
export const premiumSection = products.premium;
export const premiumPage = products.premium.page;
export const agentPage = products.premium.agentPage;
export const aiPage = products.premium.aiPage;
export const toolsPage = products.premium.toolsPage;
export const toolCatalog = agentTools;
export const home = decorate(products.home);
export const freeApps = [...products.apps].sort((a, b) => a.order - b.order).map(decorate);

function decorate(entry) {
  const name = entry.name ?? `Nexus ${entry.id.charAt(0).toUpperCase()}${entry.id.slice(1)}`;
  return { ...entry, name, platformLabels: (entry.platforms ?? []).map((id) => PLATFORM_LABELS[id] ?? id) };
}

export const premiumServices = [...products.premium.services].sort((a, b) => a.order - b.order).map(decorate);

export const findEntry = (id) => (id === home.id ? home : freeApps.find((entry) => entry.id === id) ?? premiumServices.find((entry) => entry.id === id));
export const entryPath = (entry) => {
  if (entry.id === home.id) return "/nexus-home";
  return entry.kind === "premium" ? `/premium/${entry.id}` : `/apps/${entry.id}`;
};
export const appsInArea = (code) => freeApps.filter((entry) => entry.area === code);

/** Funkcja zwraca identyfikator symbolu w sprite ikon: nazwę z treści albo jej zamiennik z icon-aliases.json. */
export const iconId = (name) => `nx-icon-${aliases[name] ?? name}`;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
