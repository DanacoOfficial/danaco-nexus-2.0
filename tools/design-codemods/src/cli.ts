// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/src/cli.ts
// Responsibility:   Implements cli.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { CODEMODS } from "./codemods.ts";
import { transformFiles } from "./files.ts";

const USAGE = `Użycie: node tools/design-codemods/src/cli.ts <codemod> [--dry-run] [--declarations] <ścieżka>...

Codemody:
${Object.entries(CODEMODS)
  .map(([name, codemod]) => `  ${name}  ${codemod.description}`)
  .join("\n")}

  --dry-run        tylko raport, bez zapisu plików
  --declarations   (nexus-ai-vars, nexus-mail-vars) zmienia także deklaracje starych zmiennych`;

export async function run(args: readonly string[]): Promise<number> {
  const flags = new Set(args.filter((argument) => argument.startsWith("--")));
  const [name, ...paths] = args.filter((argument) => !argument.startsWith("--"));
  const codemod = name === undefined || !Object.hasOwn(CODEMODS, name) ? undefined : CODEMODS[name];
  if (codemod === undefined || paths.length === 0) {
    process.stderr.write(`${USAGE}\n`);
    return 2;
  }
  const reports = await transformFiles(paths, codemod.transform, {
    declarations: flags.has("--declarations"),
    write: !flags.has("--dry-run"),
  });
  for (const report of reports) {
    process.stdout.write(`${report.path}: ${String(report.changes)} zmian\n`);
    for (const warning of report.warnings) process.stdout.write(`  uwaga: ${warning}\n`);
  }
  const total = reports.reduce((sum, report) => sum + report.changes, 0);
  process.stdout.write(`Razem ${String(total)} zmian w ${String(reports.length)} plikach\n`);
  return 0;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
