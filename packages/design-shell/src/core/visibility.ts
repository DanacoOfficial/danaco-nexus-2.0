// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/visibility.ts
// Responsibility:   Implements visibility.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ExtensionDeclaration, ShellContext, ShellExtension } from "./types.ts";

/** Identyfikator elementu powłoki z punktem Agenta; nie jest punktem rozszerzenia aplikacji. */
export const AGENT_BAR_POINT = "shell.bar.agent";

export interface VisibilityContext {
  plan: ShellContext["plan"];
  services: readonly string[];
  /** Pamięć podręczna powłoki nie przechowuje działań; wtedy punkty aplikacji są niewidoczne. */
  extensions?: readonly ShellExtension[];
}

function agentAvailable(context: VisibilityContext): boolean {
  return context.plan === "premium" && context.services.includes("agent");
}

/** Wpisy `extensions` należące do punktu i do usługi, do której konto ma dostęp. */
export function activeExtensions(
  point: string,
  context: VisibilityContext | null,
): ShellExtension[] {
  if (context?.plan !== "premium") return [];
  return (context.extensions ?? []).filter(
    (entry) => entry.point === point && context.services.includes(entry.service),
  );
}

/**
 * Funkcja sprawdza warunek pokazania punktu. Powłoka nie czyta `active`: jedynym źródłem dostępu jest `services`,
 * wyliczane po stronie serwera z tej samej migawki co zakresy tokenu.
 */
export function isExtensionVisible(point: string, context: VisibilityContext | null): boolean {
  if (context === null) return false;
  if (point === AGENT_BAR_POINT) return agentAvailable(context);
  return activeExtensions(point, context).length > 0;
}

export type SlotMode = "active" | "teaser" | "hidden";

/** Tryb slotu: aktywny, zaślepka albo brak węzła (wynika z deklaracji, nie z samego kontekstu). */
export function slotMode(
  point: string,
  context: VisibilityContext | null,
  declaration: Pick<ExtensionDeclaration, "free_behavior"> | undefined,
): SlotMode {
  if (isExtensionVisible(point, context)) return "active";
  return declaration?.free_behavior === "teaser" ? "teaser" : "hidden";
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
