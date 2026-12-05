// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/scripts/check-css-size.ts
// Responsibility:   Implements check-css-size.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const packagesDir = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const LIMITS = [
  { file: join(packagesDir, "design-tokens/dist/css/tokens.css"), maxBytes: 12 * 1024 },
];

let failed = false;
for (const { file, maxBytes } of LIMITS) {
  const size = gzipSync(readFileSync(file)).length;
  const verdict = size <= maxBytes ? "w limicie" : "PRZEKROCZONY LIMIT";
  process.stdout.write(`${file}: ${String(size)} B gzip z ${String(maxBytes)} B (${verdict})\n`);
  if (size > maxBytes) failed = true;
}
if (failed) process.exit(1);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
