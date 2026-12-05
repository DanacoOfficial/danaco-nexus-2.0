// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/src/time.ts
// Responsibility:   Implements time.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Czas w sekundach jako „m:ss” lub „h:mm:ss” (z dziesiątymi częściami, gdy są). */
export function formatTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return "0:00";
  const whole = Math.floor(seconds);
  const tenths = Math.round((seconds - whole) * 10);
  const carry = tenths === 10 ? 1 : 0;
  const total = whole + carry;
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  const fraction = tenths && tenths !== 10 ? `.${tenths}` : "";
  const mm = hours ? String(minutes).padStart(2, "0") : String(minutes);
  return `${hours ? `${hours}:` : ""}${mm}:${String(secs).padStart(2, "0")}${fraction}`;
}

/** Czas „h:mm:ss”, „m:ss” albo sekundy — liczba sekund; `null`, gdy zapis jest błędny. */
export function parseTime(value: string): number | null {
  const text = value.trim().replace(",", ".");
  if (!/^\d+(:\d{1,2}){0,2}(\.\d+)?$/.test(text)) return null;
  const parts = text.split(":").map(Number);
  if (parts.slice(1).some((part) => part >= 60)) return null;
  return parts.reduce((total, part) => total * 60 + part, 0);
}

/** Funkcja zwraca czas dla FFmpeg w postaci „HH:MM:SS.s”. */
export function ffmpegTime(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = seconds - hours * 3600 - minutes * 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  const rounded = Math.round(secs * 10) / 10;
  const [whole, fraction] = rounded.toFixed(1).split(".");
  return `${pad(hours)}:${pad(minutes)}:${pad(Number(whole))}${fraction !== "0" ? `.${fraction}` : ""}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
