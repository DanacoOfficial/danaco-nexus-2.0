// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/slot-checks-active.ts
// Responsibility:   Implements slot-checks-active.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { bodyOf, ensure, withTab, type Session, type SlotCheck } from "./check-support.js";
import type { SlotScenario } from "./harness.js";
import { actionUrl, findVisibleExtension, serviceOrigins } from "./slot-spec.js";

const always = () => true;

function extensionOf(scenario: SlotScenario) {
  const extension = findVisibleExtension(scenario.declaration.id, scenario.contexts.premium);
  ensure(extension !== undefined, "Scenariusz Premium nie zawiera wpisu extensions punktu");
  return extension;
}

function agentRequests(scenario: SlotScenario, session: Session) {
  return serviceOrigins(scenario.contexts.premium).flatMap((origin) => session.recorder.to(origin));
}

function listenForInvoke(session: Session, preventDefault: boolean): CustomEvent[] {
  const events: CustomEvent[] = [];
  session.tab.document.addEventListener("nexus-extension-invoke", (event) => {
    events.push(event as CustomEvent);
    if (preventDefault) event.preventDefault();
  });
  return events;
}

export const activeChecks: SlotCheck[] = [
  {
    name: "Premium: pozycja z etykietą działania i brak żądań przy wyświetleniu",
    applies: always,
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const slot = await session.mount("premium");
        ensure(slot.itemCount() >= 1, "Slot Premium nie pokazał działania");
        const text = slot.host.textContent ?? slot.host.shadowRoot?.textContent ?? "";
        ensure(text.includes(extensionOf(scenario).label), "Pozycja nie ma etykiety z context.extensions");
        ensure(session.recorder.requests.length === 0, "Slot Premium wysłał żądanie przy wyświetleniu");
      });
    },
  },
  {
    name: "Premium: wybór wysyła nexus-extension-invoke i dokładnie jedno POST działania",
    applies: always,
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const events = listenForInvoke(session, false);
        const slot = await session.mount("premium");
        await slot.press(0);
        const extension = extensionOf(scenario);
        ensure(events.length === 1, `Oczekiwano jednego zdarzenia nexus-extension-invoke, jest ${events.length}`);
        const detail = events[0]!.detail as { extensionId: string; point: string; context: { app: string; type: string; id: string } };
        ensure(detail.extensionId === extension.id && detail.point === scenario.declaration.id, "Zdarzenie ma zły extensionId albo point");
        ensure(detail.context.app === scenario.currentApp && detail.context.id === "resource-1", "Zdarzenie ma zły kontekst");
        const posts = agentRequests(scenario, session);
        ensure(posts.length === 1, `Oczekiwano jednego POST do usługi, jest ${posts.length}`);
        const [post] = posts;
        ensure(post!.method === "POST", "Działanie wymaga POST");
        ensure(post!.url.toString() === actionUrl(scenario.contexts.premium, extension), "Zły adres działania");
        ensure(post!.credentials === "include", "Działanie bez credentials: include");
        ensure(post!.headers["x-nexus-request"] === "1", "Brak X-Nexus-Request: 1");
        ensure((post!.headers["idempotency-key"] ?? "") !== "", "Brak Idempotency-Key");
        const body = bodyOf(post!);
        const context = body["context"] as { app?: string; type?: string; data?: Record<string, unknown> } | undefined;
        ensure(body["extension_id"] === extension.id, "Zły extension_id w ciele");
        ensure(context?.app === scenario.currentApp && context.type === "resource", "Zły context.app albo context.type");
        ensure(Object.values(context.data ?? {}).includes("resource-1"), "context.data bez identyfikatora zasobu");
      });
    },
  },
  {
    name: "Premium: anulowane nexus-extension-invoke nie wysyła działania",
    applies: always,
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const events = listenForInvoke(session, true);
        const slot = await session.mount("premium");
        await slot.press(0);
        ensure(events.length === 1, "Zdarzenie nexus-extension-invoke nie zostało wysłane");
        ensure(agentRequests(scenario, session).length === 0, "Anulowane zdarzenie nadal wysłało działanie");
      });
    },
  },
  {
    name: "Free: żadnego żądania do usług Premium, także po wyborze pozycji",
    applies: always,
    async run(harness, scenario) {
      for (const key of ["free", "premiumWithoutService", "freeWithExtension", "premiumWithExtensionOnly"] as const) {
        await withTab(harness, scenario, async (session) => {
          const slot = await session.mount(key);
          if (slot.itemCount() > 0) await slot.press(0);
          const foreign = session.recorder.outside(scenario.appOrigin);
          ensure(foreign.length === 0, `Kontekst ${key} wysłał żądanie poza własny BFF: ${foreign[0]?.url.origin}`);
        });
      }
    },
  },
];

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
