const BROWSERS: readonly (readonly [string, RegExp])[] = [
  ['Nexus One', /NexusOne\//],
  ['Edge', /Edg\//],
  ['Firefox', /Firefox\//],
  ['Chrome', /Chrome\//],
  ['Safari', /Safari\//],
];
// Kolejność ma znaczenie: User-Agent iOS zawiera „like Mac OS X”, a Androida — „Linux”.
const SYSTEMS: readonly (readonly [string, RegExp])[] = [
  ['iOS', /iPhone|iPad/],
  ['Android', /Android/],
  ['Windows', /Windows/],
  ['macOS', /Mac OS X/],
  ['Linux', /Linux/],
];

const match = (table: readonly (readonly [string, RegExp])[], userAgent: string) =>
  table.find(([, pattern]) => pattern.test(userAgent))?.[0];

/** Opis urządzenia dla listy sesji: przeglądarka i system z User-Agent. */
export function browserDevice(userAgent = navigator.userAgent) {
  const browser = match(BROWSERS, userAgent) ?? 'Browser';
  const system = match(SYSTEMS, userAgent);
  return {
    name: system === undefined ? browser : `${browser} · ${system}`,
    platform: 'web' as const,
  };
}
