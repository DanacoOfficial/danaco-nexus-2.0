// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/check-support.ts
// Responsibility:   Implements check-support.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { MountedSlot, SlotHarness, SlotScenario, SlotTab } from "./harness.js";
import { NetworkRecorder } from "./network-recorder.js";
import type { SlotShellContext } from "./slot-spec.js";

export class SlotContractViolation extends Error {
  override name = "SlotContractViolation";
}

export function ensure(condition: boolean, message: string): asserts condition {
  if (!condition) throw new SlotContractViolation(message);
}

export interface SlotCheck {
  name: string;
  applies(scenario: SlotScenario): boolean;
  run(harness: SlotHarness, scenario: SlotScenario): Promise<void>;
}

export type ContextKey = keyof SlotScenario["contexts"];

export interface Session {
  tab: SlotTab;
  recorder: NetworkRecorder;
  navigations: string[];
  mount(contextKey: ContextKey | SlotShellContext): Promise<MountedSlot>;
}

export async function withTab<T>(harness: SlotHarness, scenario: SlotScenario, body: (session: Session) => Promise<T>): Promise<T> {
  const recorder = new NetworkRecorder();
  const navigations: string[] = [];
  const tab = await harness.openTab({ fetch: recorder.fetch, navigate: (url) => navigations.push(url) });
  const mounted: MountedSlot[] = [];
  const session: Session = {
    tab,
    recorder,
    navigations,
    async mount(contextKey) {
      const context = typeof contextKey === "string" ? scenario.contexts[contextKey] : contextKey;
      const slot = await tab.mount({
        declaration: scenario.declaration,
        context,
        currentApp: scenario.currentApp,
        appOrigin: scenario.appOrigin,
        contextType: "resource",
        contextId: "resource-1",
      });
      mounted.push(slot);
      return slot;
    },
  };
  try {
    return await body(session);
  } finally {
    for (const slot of mounted) slot.unmount();
    tab.close();
  }
}

export function isHidden(host: Element): boolean {
  const shadowChildren = host.shadowRoot?.childElementCount ?? 0;
  return host.childElementCount === 0 && shadowChildren === 0 && (host.textContent ?? "").trim() === "";
}

export function bodyOf(request: { json: unknown }): Record<string, unknown> {
  ensure(typeof request.json === "object" && request.json !== null, "Ciało żądania nie jest obiektem JSON");
  return request.json as Record<string, unknown>;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
