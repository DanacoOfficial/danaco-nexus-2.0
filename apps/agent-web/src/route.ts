// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/route.ts
// Responsibility:   Implements route.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Typ opisuje widok aplikacji wskazany fragmentem adresu. */
export type Route = { view: "home" } | { view: "conversation"; id: string };

const CONVERSATION = /^#\/c\/([0-9a-fA-F-]{36})$/;

/** Funkcja odczytuje widok z fragmentu adresu (`#/` albo `#/c/<id>`). */
export function parseRoute(hash: string): Route {
  const match = CONVERSATION.exec(hash);
  return match?.[1] === undefined ? { view: "home" } : { view: "conversation", id: match[1] };
}

/** Funkcja buduje fragment adresu rozmowy. */
export function conversationHash(id: string): string {
  return `#/c/${id}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
