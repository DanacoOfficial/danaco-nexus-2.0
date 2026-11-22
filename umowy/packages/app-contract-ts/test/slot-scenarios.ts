// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import { buildScenarios, type SlotDeclaration, type SlotScenario, type SlotShellContext } from "../src/testing/index.js";

const contractsDir = fileURLToPath(new URL("../../../contracts/", import.meta.url));

function readJson<T>(relative: string): T {
  return JSON.parse(readFileSync(join(contractsDir, relative), "utf-8")) as T;
}

export function exampleDeclarations(): SlotDeclaration[] {
  return readdirSync(join(contractsDir, "examples"))
    .filter((name) => name.startsWith("premium-extensions."))
    .flatMap((name) => readJson<{ extensions: SlotDeclaration[] }>(`examples/${name}`).extensions);
}

export function exampleScenarios(declarations: SlotDeclaration[] = exampleDeclarations()): SlotScenario[] {
  return buildScenarios(declarations, {
    free: readJson<SlotShellContext>("shell-context/fixtures/valid/free.json"),
    premium: readJson<SlotShellContext>("shell-context/fixtures/valid/personal-premium.json"),
  });
}
