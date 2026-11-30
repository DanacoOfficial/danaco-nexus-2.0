// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { generateSchema } from "./schema-source.ts";

const output = fileURLToPath(new URL("../src/generated/schema.ts", import.meta.url));
mkdirSync(dirname(output), { recursive: true });
writeFileSync(output, await generateSchema());
