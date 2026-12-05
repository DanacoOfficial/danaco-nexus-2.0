// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/stage-urls.mjs
// Responsibility:   Implements stage-urls.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { join } from "node:path";
import { option, readJson, root } from "./shared.mjs";

/** Adresy wariantu z urls.<stage>.json; wariant wskazuje `--stage` (domyślnie production). */
export const stage = option("stage", process.env.SITE_STAGE ?? "production");
export const urls = readJson(join(root, `apps/home-site/src/data/urls.${stage}.json`));

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
