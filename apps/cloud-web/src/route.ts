// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/route.ts
// Responsibility:   Implements route.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Typ opisuje widok aplikacji wskazany fragmentem adresu. */
export type Route = { view: "files"; path: string } | { view: "trash" } | { view: "sync" };

/** Funkcja odczytuje widok z fragmentu adresu; nieznany fragment wskazuje korzeń plików. */
export function parseRoute(hash: string): Route {
  const value = hash.replace(/^#/, "");
  if (value === "/trash") return { view: "trash" };
  if (value === "/sync") return { view: "sync" };
  if (value.startsWith("/files")) {
    const rest = value.slice("/files".length);
    let path = "/";
    try {
      path = rest === "" ? "/" : decodeURIComponent(rest);
    } catch {
      path = "/";
    }
    return { view: "files", path: path.startsWith("/") ? path : "/" };
  }
  return { view: "files", path: "/" };
}

/** Funkcja zapisuje widok jako fragment adresu. */
export function formatRoute(route: Route): string {
  if (route.view === "trash") return "#/trash";
  if (route.view === "sync") return "#/sync";
  const encoded = route.path.split("/").map(encodeURIComponent).join("/");
  return route.path === "/" ? "#/files" : `#/files${encoded}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
