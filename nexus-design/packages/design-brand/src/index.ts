// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
export { MARKS, MARK_IDS, markById } from "./marks/index.js";
export type { Mark, MarkId } from "./marks/index.js";
export { allAssets, markAssets } from "./generator/plan.js";
export { buildManifest } from "./generator/manifest.js";
export type { Manifest, ManifestEntry, ManifestFile } from "./generator/manifest.js";
export type { Asset, Distribution } from "./generator/types.js";
