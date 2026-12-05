// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/cli.ts
// Responsibility:   Implements cli.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { fileURLToPath } from "node:url";
import { writeBoards } from "./generator/boards.js";
import { writeAssets } from "./generator/write.js";

const DEFAULT_OUTPUT = fileURLToPath(new URL(".", import.meta.url));

const [command, output = DEFAULT_OUTPUT] = process.argv.slice(2);

if (command === "build") {
  const count = await writeAssets(output);
  process.stdout.write(`Zapisano ${String(count)} zasobów w ${output}\n`);
} else if (command === "boards") {
  const count = await writeBoards(output);
  process.stdout.write(`Zapisano ${String(count)} plansz w ${output}\n`);
} else {
  process.stderr.write("Użycie: node dist/cli.js build|boards [katalog-wyjściowy]\n");
  process.exit(2);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
