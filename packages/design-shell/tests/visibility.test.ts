// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/visibility.test.ts
// Responsibility:   Implements visibility.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import {
  AGENT_BAR_POINT,
  activeExtensions,
  isExtensionVisible,
  slotMode,
} from "../src/core/visibility.ts";
import { freeContext, premiumContext } from "./support/fixtures.ts";

describe("isExtensionVisible", () => {
  it("punkt shell.bar.agent wymaga planu premium i usługi agent", () => {
    expect(isExtensionVisible(AGENT_BAR_POINT, premiumContext())).toBe(true);
    expect(isExtensionVisible(AGENT_BAR_POINT, freeContext())).toBe(false);
    expect(isExtensionVisible(AGENT_BAR_POINT, { ...premiumContext(), services: ["ai"] })).toBe(
      false,
    );
    expect(isExtensionVisible(AGENT_BAR_POINT, { ...freeContext(), services: ["agent"] })).toBe(
      false,
    );
    expect(isExtensionVisible(AGENT_BAR_POINT, null)).toBe(false);
  });

  it("punkt aplikacji wymaga planu premium, wpisu w extensions i usługi w services", () => {
    expect(isExtensionVisible("mail.message.actions", premiumContext())).toBe(true);
    expect(isExtensionVisible("mail.compose.assist", premiumContext())).toBe(false);
    expect(
      isExtensionVisible("mail.message.actions", { ...premiumContext(), services: ["ai"] }),
    ).toBe(false);
  });

  it("wpis extensions nie wystarcza koncie Free", () => {
    const wrong = {
      ...freeContext(),
      extensions: premiumContext().extensions,
      services: ["agent"],
    };
    expect(isExtensionVisible("mail.message.actions", wrong)).toBe(false);
    expect(activeExtensions("mail.message.actions", wrong)).toEqual([]);
  });

  it("pamięć podręczna bez działań nie pokazuje punktów aplikacji", () => {
    expect(
      isExtensionVisible("mail.message.actions", { plan: "premium", services: ["agent"] }),
    ).toBe(false);
  });
});

describe("slotMode", () => {
  it("wybiera tryb z kontekstu i deklaracji", () => {
    expect(slotMode("mail.message.actions", premiumContext(), undefined)).toBe("active");
    expect(slotMode("mail.message.actions", freeContext(), { free_behavior: "teaser" })).toBe(
      "teaser",
    );
    expect(slotMode("mail.message.actions", freeContext(), { free_behavior: "hidden" })).toBe(
      "hidden",
    );
    expect(slotMode("mail.message.actions", freeContext(), undefined)).toBe("hidden");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
