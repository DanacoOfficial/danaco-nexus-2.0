// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Glyph } from "../geometry/glyph.js";
import type { Gradient } from "../gradients.js";

export const MARK_IDS = [
  "nexus",
  "home",
  "mail",
  "one",
  "cloud",
  "photos",
  "calendar",
  "contacts",
  "password",
  "wallet",
  "chat",
  "search",
  "premium",
  "agent",
  "ai",
  "memory",
  "workspace",
  "builder",
  "studio",
  "video",
  "audio",
  "agents",
] as const;

export type MarkId = (typeof MARK_IDS)[number];

export interface WordPart {
  readonly text: string;
  readonly role: "brand" | "product";
}

export interface Mark {
  readonly id: MarkId;
  readonly productName: string;
  readonly wordmark: readonly WordPart[];
  readonly tile: Gradient;
  /** Pole zawiera biel albo gradient (usługi Premium: Aurora na kaflu Night). */
  readonly glyphPaint: "white" | Gradient;
  /** Cień glifu pod kreską (`brand.glyph-shadow`) tam, gdzie biel nie daje 3:1 na przystankach gradientu. */
  readonly glyphShadow: boolean;
  readonly glyph: Glyph;
  /** Znak ma pozycję w rejestrze aplikacji i plik `icons/app/<id>.svg`. */
  readonly inRegistry: boolean;
}

export const nexusWord = (product?: string): WordPart[] => [
  { text: "nexus", role: "brand" },
  ...(product === undefined ? [] : [{ text: product, role: "product" as const }]),
];

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
