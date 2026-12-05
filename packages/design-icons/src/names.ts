// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { iconNodes } from "./generated/icon-nodes.ts";

export type IconName = keyof typeof iconNodes;

export const iconNames = Object.keys(iconNodes) as IconName[];

export function isIconName(value: string): value is IconName {
  return Object.hasOwn(iconNodes, value);
}
