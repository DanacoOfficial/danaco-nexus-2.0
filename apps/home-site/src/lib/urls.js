// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/urls.js
// Responsibility:   Implements urls.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { SITE_URL, urls } from "./stage.js";
import { findEntry } from "./products.js";

const HOME_LOGIN_PATH = "/api/home/v1/auth/login";
const SOURCE_PATTERN = /^witryna-[a-z0-9-]{1,72}$/;

/** Pełny adres strony witryny; ścieżka "/" daje adres główny. */
export const absoluteUrl = (path) => (path === "/" ? `${SITE_URL}/` : `${SITE_URL}${path}`);

/** Funkcja zwraca adres źródła rejestracji: "witryna-" i adres strony z myślnikami zamiast ukośników. */
export function signupSource(path) {
  const slug = path.replace(/^\/+|\/+$/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  return slug ? `witryna-${slug}` : "witryna-glowna";
}

/** Funkcja zwraca adres logowania: trasę BFF Nexus Home bez parametrów. */
export const loginUrl = () => `${urls.home}${HOME_LOGIN_PATH}`;

/** Rejestracja konta Free: ta sama trasa z parametrami z listy dozwolonej (website.md, rozdział „Logowanie i rejestracja”). */
export function signupUrl({ page, app }) {
  const source = signupSource(page);
  if (!SOURCE_PATTERN.test(source)) throw new Error(`Niepoprawny parametr source: ${source}`);
  if (app && !findEntry(app)) throw new Error(`Nieznana aplikacja w parametrze app: ${app}`);
  const query = new URLSearchParams({ screen: "register", plan: "free" });
  if (app) query.set("app", app);
  query.set("source", source);
  return `${urls.home}${HOME_LOGIN_PATH}?${query}`;
}

/** Wybór Premium: ta sama trasa, plan premium; kod planu (tier) dojdzie z cennika po przejęciu go z nexus-billing. */
export function premiumUrl({ page, app }) {
  const source = signupSource(page);
  if (!SOURCE_PATTERN.test(source)) throw new Error(`Niepoprawny parametr source: ${source}`);
  if (app && !findEntry(app)) throw new Error(`Nieznana usługa w parametrze app: ${app}`);
  const query = new URLSearchParams({ screen: "register", plan: "premium" });
  if (app) query.set("app", app);
  query.set("source", source);
  return `${urls.home}${HOME_LOGIN_PATH}?${query}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
