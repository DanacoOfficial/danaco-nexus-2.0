// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/shell-demo.ts
// Responsibility:   Implements shell-demo.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { reportProblem, SHELL_EVENT } from "@nexus/design-shell/core";
import type { ExtensionDeclaration } from "@nexus/design-shell/core";
import premium from "../extensions/premium.json" with { type: "json" };

export interface DemoParams {
  app: string;
}

export function readParams(): DemoParams {
  return { app: new URLSearchParams(location.search).get("app") ?? "mail" };
}

/** Stała zawiera deklaracje punktów galerii z `extensions/premium.json` galerii, w kształcie przyjmowanym przez slot. */
export const declarations: readonly ExtensionDeclaration[] = premium.extensions.map((entry) => ({
  id: entry.id,
  app: entry.app,
  place: entry.place as ExtensionDeclaration["place"],
  free_behavior: entry.free_behavior as ExtensionDeclaration["free_behavior"],
}));

export const TEASER_LABELS: Readonly<Record<string, string>> = {
  "home.gallery.toolbar": "Podsumuj wiadomość",
};

/** Wywołanie API aplikacji, które odpowiada problemem 402 albo 429; powłoka pokazuje baner. */
export async function callDemoApi(app: string, kind: "premium" | "limit"): Promise<void> {
  const response = await fetch(`/api/${app}/v1/demo/${kind}`, {
    credentials: "same-origin",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) await reportProblem(response);
}

declare global {
  interface Window {
    shellEvents?: { type: string; detail: unknown }[];
  }
}

/** Zapisuje zdarzenia powłoki w `window.shellEvents`, żeby testy mogły je odczytać. */
export function recordShellEvents(): void {
  window.shellEvents = [];
  for (const type of Object.values(SHELL_EVENT)) {
    document.addEventListener(type, (event) => {
      window.shellEvents?.push({ type, detail: (event as CustomEvent).detail });
      if (type === SHELL_EVENT.sessionExpired) {
        const status = document.getElementById("host-status");
        if (status) status.textContent = "Sesja wygasła. Zaloguj się ponownie.";
      }
    });
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
