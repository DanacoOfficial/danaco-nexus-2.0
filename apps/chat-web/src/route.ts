// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/route.ts
// Responsibility:   Implements route.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Typ opisuje widok aplikacji wskazany fragmentem adresu. */
export type Route =
  | { view: "inbox" }
  | { view: "conversation"; id: string; seq: number | undefined }
  | { view: "settings" };

const CONVERSATION = /^#\/c\/([0-9a-fA-F-]{36})(?:\?seq=(\d+))?$/;

/** Funkcja odczytuje widok z fragmentu adresu (`#/`, `#/c/<id>`, `#/settings`). */
export function parseRoute(hash: string): Route {
  if (hash === "#/settings") return { view: "settings" };
  const match = CONVERSATION.exec(hash);
  if (match?.[1] !== undefined) {
    return { view: "conversation", id: match[1], seq: match[2] === undefined ? undefined : Number(match[2]) };
  }
  return { view: "inbox" };
}

/** Funkcja buduje fragment adresu widoku. */
export function routeHash(route: Route): string {
  if (route.view === "settings") return "#/settings";
  if (route.view === "conversation") return `#/c/${route.id}`;
  return "#/";
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
