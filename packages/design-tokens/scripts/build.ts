// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/scripts/build.ts
// Responsibility:   Implements build.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { join } from "node:path";
import { buildTokens } from "../src/generator/build.ts";

const packageDir = join(import.meta.dirname, "..");
const written = await buildTokens(
  join(packageDir, "tokens"),
  join(packageDir, "dist"),
  join(packageDir, "compat"),
);
process.stdout.write(
  `Zbudowano ${String(written.length)} plików tokenów w ${join(packageDir, "dist")}\n`,
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
