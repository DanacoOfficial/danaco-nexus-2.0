// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { atomFeed } from "../../lib/feeds.js";

export const GET = () => new Response(atomFeed(), { headers: { "Content-Type": "application/atom+xml; charset=utf-8" } });
