// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/components.ts
// Responsibility:   Implements components.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Wykaz parytetu z `@nexus/design-react` (bez podścieżki `auth`): nazwa komponentu React
 * i element `nx-*`, który go odpowiada. Test parytetu porównuje ten wykaz z eksportami React
 * i z elementami zarejestrowanymi w tym pakiecie.
 */
export const componentElements = {
  Button: "nx-button",
  IconButton: "nx-icon-button",
  Kbd: "nx-kbd",
  Field: "nx-field",
  TextField: "nx-text-field",
  PasswordField: "nx-password-field",
  OneTimeCodeField: "nx-one-time-code-field",
  Textarea: "nx-textarea",
  Select: "nx-select",
  Checkbox: "nx-checkbox",
  Switch: "nx-switch",
  Dialog: "nx-dialog",
  Sheet: "nx-sheet",
  Menu: "nx-menu",
  Tooltip: "nx-tooltip",
  CommandPalette: "nx-command-palette",
  Card: "nx-card",
  Badge: "nx-badge",
  Tag: "nx-tag",
  Avatar: "nx-avatar",
  Table: "nx-table",
  Tabs: "nx-tabs",
  Progress: "nx-progress",
  ProgressRing: "nx-progress-ring",
  Spinner: "nx-spinner",
  Skeleton: "nx-skeleton",
  EmptyState: "nx-empty-state",
  ToastRegion: "nx-toast-region",
  Announcer: "nx-announcer",
  SidePanel: "nx-side-panel",
  Stack: "nx-stack",
  Cluster: "nx-cluster",
  PageTransition: "nx-page-transition",
  Stagger: "nx-stagger",
  AgentStatus: "nx-agent-status",
  BeforeAfterCompare: "nx-before-after-compare",
} as const;

/** Elementy bez osobnego komponentu React: pozycja menu jest w React daną (`MenuItemData`). */
export const supplementaryElements = {
  "nx-menu-item": "pozycja menu zapisana w znaczniku (w React obiekt MenuItemData)",
} as const;

/**
 * Komponenty React bez elementu: zależą od mechanizmów samego Reacta. Granicę błędów daje
 * w Lit zdarzenie `error` okna, a dostawcę powiadomień metody `show`, `patch` i `dismiss`
 * elementu `nx-toast-region`.
 */
export const reactOnlyComponents = {
  ErrorBoundary: "granica błędów renderowania React",
  ToastProvider: "kontekst React; w Lit interfejs programistyczny elementu nx-toast-region",
} as const;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
