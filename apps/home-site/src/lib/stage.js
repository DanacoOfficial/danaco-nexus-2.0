// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import production from "../data/urls.production.json" with { type: "json" };
import staging from "../data/urls.staging.json" with { type: "json" };

const STAGES = { production, staging };

/** Wartości z urls.<stage>.json dla budowy wybranej zmienną SITE_STAGE (domyślnie production). */
export const urls = STAGES[process.env.SITE_STAGE ?? "production"];
export const SITE_URL = urls.site.replace(/\/+$/, "");
