// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { writeGeneratedFiles } from "../src/generator/generate.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
for (const file of writeGeneratedFiles(packageDir)) {
  process.stdout.write(`${file}\n`);
}
