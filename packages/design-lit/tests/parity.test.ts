// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/parity.test.ts
// Responsibility:   Implements parity.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { describe, expect, it } from "vitest";
import * as react from "@nexus/design-react";
import {
  componentElements,
  reactOnlyComponents,
  supplementaryElements,
} from "../src/components.ts";
import { registeredElements } from "../src/index.ts";

function isComponentName(name: string): boolean {
  return /^[A-Z]/.test(name);
}

function difference(left: readonly string[], right: readonly string[]): string[] {
  return left.filter((item) => !right.includes(item));
}

describe("parytet z @nexus/design-react", () => {
  const reactComponents = Object.keys(react).filter(isComponentName).sort();
  const mapped = [...Object.keys(componentElements), ...Object.keys(reactOnlyComponents)].sort();

  it("wykaz komponentów React (bez podścieżki auth) = wykaz elementów nx-* (0 różnic)", () => {
    expect(difference(reactComponents, mapped)).toEqual([]);
    expect(difference(mapped, reactComponents)).toEqual([]);
  });

  it("każdy komponent React ma element nx-* albo uzasadniony wyjątek, nigdy oba", () => {
    for (const name of reactComponents) {
      const hasElement = name in componentElements;
      const isException = name in reactOnlyComponents;
      expect(hasElement !== isException, name).toBe(true);
    }
  });

  it("elementy zarejestrowane w pakiecie = elementy z wykazu parytetu (0 różnic)", () => {
    const expected = [
      ...Object.values(componentElements),
      ...Object.keys(supplementaryElements),
    ].sort();
    const registered = [...registeredElements()].sort();
    expect(difference(registered, expected)).toEqual([]);
    expect(difference(expected, registered)).toEqual([]);
    expect(new Set(Object.values(componentElements)).size).toBe(
      Object.keys(componentElements).length,
    );
  });

  it("wszystkie elementy mają przedrostek nx- i są zdefiniowane w przeglądarce", () => {
    for (const tag of registeredElements()) {
      expect(tag.startsWith("nx-")).toBe(true);
      expect(customElements.get(tag), tag).toBeDefined();
    }
    expect(customElements.get("nx-icon")).toBeDefined();
  });

  it("wyjątki mają uzasadnienie", () => {
    for (const reason of Object.values(reactOnlyComponents))
      expect(reason.length).toBeGreaterThan(10);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
