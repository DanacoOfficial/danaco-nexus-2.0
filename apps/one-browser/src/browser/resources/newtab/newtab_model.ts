// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/newtab/newtab_model.ts
// Responsibility:   Implements newtab_model.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — typy, stałe i funkcje czyste strony nowej karty (ADR-0034, ADR-0048): ustawienia z localStorage,
// kategorie pogody i nazwy skrótów.

export type Mode = 'ask'|'web';
export type Section = 'clock'|'weather'|'tiles'|'cards';
export type WeatherKind = 'clear'|'partly'|'cloudy'|'fog'|'drizzle'|'rain'|'snow'|'storm';

export interface Shortcut {
  title: string;
  url: string;
  // Pole zawiera ikonę z zasobów strony (skrót wbudowany); gdy go brak, używany jest favicon strony z lokalnej bazy
  // przeglądarki.
  icon?: string;
  custom?: boolean;
}

export interface Starter {
  label: string;
  prompt: string;
}

// Ustawienia „Dostosuj” są wygodą tego profilu przeglądarki (localStorage strony), nie danymi konta.
export const MODE_KEY = 'nexus-newtab-mode';
export const HIDDEN_KEY = 'nexus-newtab-hidden';
export const CITY_KEY = 'nexus-newtab-city';
export const SHORTCUTS_KEY = 'nexus-newtab-shortcuts';
export const MAX_TILES = 8;

// Stała opisuje skrót wbudowany: konto i usługi Nexusa (ADR-0042).
export const DANACO_NEXUS_2_SHORTCUT: Shortcut = {
  title: 'Nexus',
  url: 'https://danaco-nexus.pl/',
  icon: 'danaco_nexus_symbol.svg',
};

// Barwy grup kart Chromium (tab_groups::TabGroupColorId) dla kropki karty workspace'u.
export const GROUP_COLORS: Record<string, string> = {
  grey: '#5f6368',
  blue: '#1a73e8',
  red: '#d93025',
  yellow: '#f9ab00',
  green: '#188038',
  pink: '#d01884',
  purple: '#a142f4',
  cyan: '#007b83',
  orange: '#fa903e',
};

export function readJson<T>(key: string, fallback: T): T {
  try {
    return JSON.parse(window.localStorage.getItem(key) ?? 'null') ?? fallback;
  } catch {
    return fallback;
  }
}

// Funkcja zwraca kategorie kodów pogody WMO (https://open-meteo.com/en/docs, „WMO Weather interpretation codes”).
export function weatherKind(code: number): WeatherKind {
  if (code === 0) {
    return 'clear';
  }
  if (code <= 2) {
    return 'partly';
  }
  if (code === 3) {
    return 'cloudy';
  }
  if (code <= 48) {
    return 'fog';
  }
  if (code <= 57) {
    return 'drizzle';
  }
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) {
    return 'snow';
  }
  return code >= 95 ? 'storm' : 'rain';
}

// Funkcja zwraca krótką nazwę serwisu z tytułu strony: część przed separatorem („GitHub · Change is constant” daje
// „GitHub”, „LinkedIn: Zaloguj się” daje „LinkedIn”); bez tytułu zwraca host bez „www.”.
export function siteName(title: string, host: string): string {
  const name = title.split(/\s[·|–—-]\s|:\s|,\s/)[0]!.trim();
  return name || host.replace(/^www\./, '');
}

export function readHidden(): Set<Section> {
  try {
    return new Set(JSON.parse(window.localStorage.getItem(HIDDEN_KEY) ?? '[]'));
  } catch {
    return new Set();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
