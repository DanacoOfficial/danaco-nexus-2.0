// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { sitemapXml } from "../lib/channels.js";

export const GET = () => new Response(sitemapXml(), { headers: { "Content-Type": "application/xml; charset=utf-8" } });
