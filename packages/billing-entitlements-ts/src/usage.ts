// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/src/usage.ts
// Responsibility:   Implements usage.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const BYTE_UNITS = ["B", "KB", "MB", "GB", "TB"] as const;
const BYTE_STEP = 1024;

function formatNumber(value: number): string {
  const rounded = Math.round(value * 10) / 10;
  return String(rounded).replace(".", ",");
}

function formatBytes(value: number): string {
  let scaled = value;
  let index = 0;
  while (scaled >= BYTE_STEP && index < BYTE_UNITS.length - 1) {
    scaled /= BYTE_STEP;
    index += 1;
  }
  return `${formatNumber(scaled)} ${BYTE_UNITS[index] ?? "B"}`;
}

export function formatQuantity(value: number, unit: string): string {
  return unit === "B" ? formatBytes(value) : `${formatNumber(value)} ${unit}`;
}

export function formatUsageLabel(used: number, limit: number, unit: string): string {
  return `${formatQuantity(used, unit)} z ${formatQuantity(limit, unit)}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
