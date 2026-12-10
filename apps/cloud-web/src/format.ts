// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/format.ts
// Responsibility:   Implements format.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

const UNITS = ["B", "KB", "MB", "GB", "TB"] as const;

/** Funkcja zapisuje liczbę bajtów w jednostkach dwójkowych z polskim separatorem dziesiętnym. */
export function formatBytes(bytes: number): string {
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < UNITS.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const digits = unit === 0 || value >= 10 ? 0 : 1;
  return `${value.toLocaleString("pl-PL", { maximumFractionDigits: digits })} ${UNITS[unit]}`;
}

const DATE_FORMAT = new Intl.DateTimeFormat("pl-PL", { dateStyle: "medium", timeStyle: "short" });

/** Funkcja zapisuje znacznik czasu ISO 8601 jako datę i godzinę w formacie polskim. */
export function formatDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "" : DATE_FORMAT.format(date);
}

/** Funkcja łączy ścieżkę folderu z nazwą elementu. */
export function joinPath(folder: string, name: string): string {
  return folder === "/" ? `/${name}` : `${folder}/${name}`;
}

/** Funkcja zwraca ścieżkę folderu nadrzędnego. */
export function parentOf(path: string): string {
  const index = path.lastIndexOf("/");
  return index <= 0 ? "/" : path.slice(0, index);
}

/** Funkcja zwraca kolejne poziomy ścieżki od korzenia do wskazanego folderu. */
export function crumbsOf(path: string): { name: string; path: string }[] {
  const parts = path.split("/").filter((part) => part !== "");
  const crumbs = [{ name: "Moje pliki", path: "/" }];
  let current = "";
  for (const part of parts) {
    current = `${current}/${part}`;
    crumbs.push({ name: part, path: current });
  }
  return crumbs;
}

/** Funkcja sprawdza nazwę nowego elementu i zwraca opis błędu albo `undefined`. */
export function nameError(name: string): string | undefined {
  const trimmed = name.trim();
  if (trimmed === "") return "Podaj nazwę.";
  if (trimmed === "." || trimmed === "..") return "Ta nazwa jest zarezerwowana.";
  if (/[/\\]/.test(trimmed)) return "Nazwa nie może zawierać znaków / ani \\.";
  if (trimmed.length > 250) return "Nazwa może mieć najwyżej 250 znaków.";
  return undefined;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
