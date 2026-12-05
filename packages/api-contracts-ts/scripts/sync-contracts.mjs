// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/scripts/sync-contracts.mjs
// Responsibility:   Implements sync-contracts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { cpSync, mkdirSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const packageDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const contracts = join(packageDir, "..", "..", "contracts", "schemas");
const target = join(packageDir, "data");

mkdirSync(target, { recursive: true });
cpSync(join(contracts, "problems.json"), join(target, "problems.json"));
cpSync(join(contracts, "events"), join(target, "events"), {
  recursive: true,
  filter: (source) => basename(source) !== "fixtures",
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
