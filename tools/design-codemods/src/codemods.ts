// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/src/codemods.ts
// Responsibility:   Implements codemods.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import nexusAi from "@nexus/design-tokens/compat/nexus-ai.json" with { type: "json" };
import nexusMail from "@nexus/design-tokens/compat/nexus-mail.json" with { type: "json" };
import { renameOneSpace } from "./one-space.ts";
import { createRenameVariables } from "./rename-variables.ts";
import { renameThemeClass } from "./theme-class.ts";
import type { Transform } from "./types.ts";

export interface Codemod {
  readonly description: string;
  readonly transform: Transform;
}

export const CODEMODS: Readonly<Record<string, Codemod>> = {
  "nexus-ai-vars": {
    description: "stare zmienne Nexus AI (--fg, --space-4, …) → --nx-*",
    transform: createRenameVariables(nexusAi),
  },
  "nexus-mail-vars": {
    description: "zmienne Nexus Mail --nm-* → --nx-*",
    transform: createRenameVariables(nexusMail),
  },
  "nexus-one-space": {
    description: "odstępy Nexus One --nx-space-1…11 → skala @nexus/design-tokens (jednorazowo)",
    transform: renameOneSpace,
  },
  "theme-class": {
    description: "klasa .dark → atrybut data-theme",
    transform: renameThemeClass,
  },
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
