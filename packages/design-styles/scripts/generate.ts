// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-styles/scripts/generate.ts
// Responsibility:   Implements generate.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { writeComponentCssModule } from "../src/generator/component-css.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
process.stdout.write(`${writeComponentCssModule(packageDir)}\n`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
