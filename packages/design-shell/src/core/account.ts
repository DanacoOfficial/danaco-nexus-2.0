// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/account.ts
// Responsibility:   Implements account.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { pl } from "../messages/index.ts";
import type { AccountAction } from "./events.ts";
import type { ThemePreference } from "./types.ts";
import type { ShellView } from "./view.ts";

/** Interfejs opisuje pozycję menu konta; kształt jest zgodny z `MenuItemData` z `@nexus/design-react` i
/** `@nexus/design-lit`. */
export interface AccountMenuItem {
  id: string;
  label: string;
  description?: string;
  checked?: boolean;
  onSelect: () => void;
}

export type AccountMenuEntry =
  | AccountMenuItem
  | { type: "separator" }
  | { type: "group"; label: string; items: AccountMenuItem[] };

const THEME_LABELS: Readonly<Record<ThemePreference, string>> = {
  system: pl.account.themeSystem,
  light: pl.account.themeLight,
  dark: pl.account.themeDark,
};

const THEMES: readonly ThemePreference[] = ["system", "light", "dark"];

/** Funkcja zwraca pozycje menu konta: profil, bezpieczeństwo, urządzenia, pomoc, motyw i wylogowanie. */
export function accountEntries(
  view: ShellView,
  onAction: (action: AccountAction) => void,
  onTheme: (theme: ThemePreference) => void,
): AccountMenuEntry[] {
  const run = (action: AccountAction) => () => {
    onAction(action);
  };
  const email = view.user?.email;
  const heading = [view.user?.name, view.planLabel].filter(Boolean).join(" · ");
  return [
    {
      type: "group",
      label: heading,
      items: [
        {
          id: "profile",
          label: pl.account.profile,
          ...(email ? { description: email } : {}),
          onSelect: run("profile"),
        },
        { id: "security", label: pl.account.security, onSelect: run("security") },
        { id: "devices", label: pl.account.devices, onSelect: run("devices") },
        { id: "help", label: pl.account.help, onSelect: run("help") },
      ],
    },
    { type: "separator" },
    {
      type: "group",
      label: pl.account.theme,
      items: THEMES.map((theme) => ({
        id: `theme-${theme}`,
        label: THEME_LABELS[theme],
        checked: view.theme === theme,
        onSelect: () => {
          onTheme(theme);
        },
      })),
    },
    { type: "separator" },
    { id: "logout", label: pl.account.logout, onSelect: run("logout") },
  ];
}

const MAX_COUNT = 99;

/** Napis licznika powiadomień: `null`, gdy nie ma czego pokazać; powyżej 99 „99+”. */
export function unreadLabel(count: number | null): string | null {
  if (count === null || count <= 0) return null;
  return count > MAX_COUNT ? `${String(MAX_COUNT)}+` : String(count);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
