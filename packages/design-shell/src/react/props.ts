// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/props.ts
// Responsibility:   Implements props.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactNode } from "react";
import type {
  ProblemDetails,
  ShellContext,
  ShellDataSource,
  ShellEventDetails,
  ShellEventName,
  ShellLinks,
  ShellStatus,
  ThemePreference,
} from "../core/index.ts";

/** Wywołanie zwrotne odpowiadające zdarzeniu `nexus-*`; `event.preventDefault()` wyłącza zachowanie domyślne. */
export type ShellHandler<Name extends ShellEventName> = (
  detail: ShellEventDetails[Name],
  event: CustomEvent<ShellEventDetails[Name]>,
) => void;

export interface NexusShellProps {
  /** Pole wskazuje aplikację bieżącą: przełącznik ją wyróżnia, a pasek pokazuje jej znak i nazwę. */
  currentApp: string;
  /** Kontekst pobrany wcześniej przez aplikację; nie jest wymagany, gdy podano `dataSource`. */
  context?: ShellContext | null;
  /** Gdy podany, powłoka sama pobiera i odświeża kontekst. */
  dataSource?: ShellDataSource;
  /** Nadpisuje `context.unread_count`; `null` ukrywa licznik. */
  unreadCount?: number | null;
  theme?: ThemePreference;
  status?: ShellStatus;
  problem?: ProblemDetails | null;
  /** Pole zawiera szablon adresu wyszukiwania z `{q}`. */
  searchUrl?: string;
  /** Skrót ustawiający fokus w polu wyszukiwania; pusty napis go wyłącza. */
  searchShortcut?: string;
  /** Pole zawiera identyfikator `<main>` dla odnośnika „Przejdź do treści”. */
  mainId?: string;
  links?: Partial<ShellLinks>;
  /** Wymusza układ wąski; domyślnie decyduje punkt przełamania `md` (768 px). */
  compact?: boolean;
  /** Zawartość zastępująca domyślny przycisk Agenta; renderowana tylko, gdy punkt jest widoczny. */
  agentSlot?: ReactNode;
  /** Pole zawiera przyciski aplikacji w pasku (maksymalnie trzy). */
  actions?: ReactNode;
  /** Funkcja zwraca adres ikony aplikacji dla identyfikatora `app-<id>`. */
  appIconUrl?: (icon: string) => string;
  /** Środowisko `dev`: dopuszcza adresy `http://localhost`. */
  allowLocalhost?: boolean;
  onAppSwitch?: ShellHandler<"nexus-app-switch">;
  onSearchSubmit?: ShellHandler<"nexus-search-submit">;
  onNotificationsOpen?: ShellHandler<"nexus-notifications-open">;
  onAccountAction?: ShellHandler<"nexus-account-action">;
  onThemeChange?: ShellHandler<"nexus-theme-change">;
  onPremiumUpgrade?: ShellHandler<"nexus-premium-upgrade">;
  onPremiumDismiss?: ShellHandler<"nexus-premium-dismiss">;
  onAgentOpen?: ShellHandler<"nexus-agent-open">;
  onSessionExpired?: ShellHandler<"nexus-session-expired">;
  onShellError?: ShellHandler<"nexus-shell-error">;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
