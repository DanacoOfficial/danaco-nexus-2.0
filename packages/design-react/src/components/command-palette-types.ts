// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/command-palette-types.ts
// Responsibility:   Implements command-palette-types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactNode } from "react";
import type { BaseProps, IconSlot, Shortcut } from "../types.ts";

export type CommandGroup = "files" | "conversations" | "projects" | "commands" | "tools";
export type CommandMode = "all" | "commands" | "files" | "projects" | "help";

export interface CommandRunOptions {
  /** Pole włącza otwarcie pozycji w drugim panelu okna (Shift+Enter albo Ctrl/⌘+kliknięcie). */
  sideBySide?: boolean;
}

export interface CommandItem {
  id: string;
  group: CommandGroup;
  label: string;
  description?: string;
  icon?: IconSlot;
  shortcut?: Shortcut;
  meta?: string;
  /** Pole oznacza trafienie po znaczeniu, nie po słowach. */
  semanticMatch?: boolean;
  preview?: () => ReactNode;
  /** Pozycję można otworzyć w drugim panelu okna. */
  sideBySide?: boolean;
  onRun: (options: CommandRunOptions) => void;
}

export interface CommandPaletteProps extends BaseProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: CommandMode;
  onModeChange: (mode: CommandMode) => void;
  query: string;
  onQueryChange: (query: string) => void;
  items: readonly CommandItem[];
  semantic?: boolean;
  onSemanticChange?: (semantic: boolean) => void;
  loading?: boolean;
  onAskAssistant: (query: string) => void;
  showPreview?: boolean;
  /** Opis pod komunikatem „Nic nie pasuje”. */
  emptyDescription?: string;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
