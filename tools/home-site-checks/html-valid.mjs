// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/html-valid.mjs
// Responsibility:   Implements html-valid.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { spawnSync } from "node:child_process";
import { distDirectory, finish } from "./shared.mjs";

const result = spawnSync("vnu", ["--skip-non-html", "--errors-only", distDirectory()], { encoding: "utf8" });
if (result.error) finish("html", [`nie można uruchomić vnu: ${result.error.message}`], "");
const output = `${result.stdout}${result.stderr}`.trim();
finish("html", result.status === 0 ? [] : output.split("\n").filter(Boolean), "Nu Html Checker: 0 błędów");

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
