// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/slot-checks-hidden.ts
// Responsibility:   Implements slot-checks-hidden.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { ensure, isHidden, withTab, type SlotCheck } from "./check-support.js";

const hidden = (behavior: string) => (scenario: { declaration: { free_behavior: string } }) => scenario.declaration.free_behavior === behavior;

export const hiddenChecks: SlotCheck[] = [
  {
    name: "Free, hidden: brak węzła DOM i brak żądań",
    applies: hidden("hidden"),
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const slot = await session.mount("free");
        ensure(isHidden(slot.host), "Slot hidden zostawił węzły potomne, cień z treścią albo tekst");
        ensure(slot.itemCount() === 0, "Slot hidden udostępnia pozycje do wyboru");
        ensure(session.recorder.requests.length === 0, "Slot hidden wysłał żądanie");
      });
    },
  },
  {
    name: "Premium bez usługi punktu, hidden: brak węzła DOM i brak żądań",
    applies: hidden("hidden"),
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const slot = await session.mount("premiumWithoutService");
        ensure(isHidden(slot.host), "Konto bez usługi punktu widzi węzły slotu hidden");
        ensure(session.recorder.requests.length === 0, "Konto bez usługi punktu wysłało żądanie");
      });
    },
  },
  {
    name: "Free z wpisem extensions, hidden: brak węzła DOM i brak żądań",
    applies: hidden("hidden"),
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const slot = await session.mount("freeWithExtension");
        ensure(isHidden(slot.host), "Wpis extensions pokazał działanie Premium koncie Free");
        ensure(session.recorder.requests.length === 0, "Konto Free z wpisem extensions wysłało żądanie");
      });
    },
  },
  {
    name: "Premium z wpisem extensions bez usługi w services, hidden: brak węzła DOM i brak żądań",
    applies: hidden("hidden"),
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const slot = await session.mount("premiumWithExtensionOnly");
        ensure(isHidden(slot.host), "Wpis extensions bez usługi w services pokazał działanie Premium");
        ensure(session.recorder.requests.length === 0, "Wpis extensions bez usługi w services wysłał żądanie");
      });
    },
  },
];

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
