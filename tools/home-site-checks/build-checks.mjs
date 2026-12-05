// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/build-checks.mjs
// Responsibility:   Implements build-checks.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { distDirectory, option } from "./shared.mjs";

const directory = dirname(fileURLToPath(import.meta.url));
const production = distDirectory();
const staging = join(production, "..", "site-staging");

/** Kontrole jakości budowy (website.md, rozdział „Kontrola jakości budowy”), każda w osobnym procesie; [skrypt, argumenty]. */
const CHECKS = [
  ["prices.mjs", ["--dist", production]],
  ["routes.mjs", ["--dist", production]],
  ["cta.mjs", ["--dist", production]],
  ["cta.mjs", ["--dist", staging]],
  ["addresses.mjs", ["--dist", production]],
  ["content-pages.mjs", ["--dist", production]],
  ["feeds.mjs", ["--dist", production]],
  ["search.mjs", ["--dist", production]],
  ["html-valid.mjs", ["--dist", production]],
  ["html-valid.mjs", ["--dist", staging]],
  ["links.mjs", ["--dist", production, "--stage", "production"]],
  ["links.mjs", ["--dist", staging, "--stage", "staging"]],
  ["free-without-ai.mjs", ["--dist", production]],
  ["footer.mjs", ["--dist", production]],
  ["legal.mjs", ["--dist", production]],
  ["form.mjs", ["--dist", production]],
  ["placeholders.mjs", ["--dist", production]],
  ["two-builds.mjs", ["--dist", production]],
];
if (option("external", "no") === "yes") CHECKS.push(["external-links.mjs", ["--dist", production]]);

let failed = 0;
for (const [script, args] of CHECKS) {
  const result = spawnSync("node", [join(directory, script), ...args], { stdio: "inherit" });
  if (result.status !== 0) failed += 1;
}
if (failed) {
  console.error(`build-checks: ${failed} kontroli niezaliczonych`);
  process.exit(1);
}
console.log(`build-checks: ${CHECKS.length} kontroli zaliczonych`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
