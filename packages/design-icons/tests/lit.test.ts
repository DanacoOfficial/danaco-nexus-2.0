// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/tests/lit.test.ts
// Responsibility:   Implements lit.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import { NxIcon } from "../src/lit/index.ts";

async function mount(attributes: Record<string, string>): Promise<NxIcon> {
  const element = document.createElement("nx-icon");
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, value);
  }
  document.body.append(element);
  await element.updateComplete;
  return element;
}

afterEach(() => {
  document.body.replaceChildren();
});

describe("element nx-icon", () => {
  it("jest zarejestrowany pod nazwą nx-icon", () => {
    expect(customElements.get("nx-icon")).toBe(NxIcon);
  });

  it("ponowne wczytanie modułu nie rejestruje elementu drugi raz", async () => {
    vi.resetModules();
    await expect(import("../src/lit/index.ts")).resolves.toHaveProperty("NxIcon");
    expect(customElements.get("nx-icon")).toBe(NxIcon);
  });

  it("rysuje ikonę wskazaną atrybutem name", async () => {
    const element = await mount({ name: "check" });
    const svg = element.shadowRoot?.querySelector("svg");
    expect(svg?.getAttribute("viewBox")).toBe("0 0 24 24");
    expect(svg?.getAttribute("width")).toBe("24");
    expect(svg?.getAttribute("aria-hidden")).toBe("true");
    expect(svg?.querySelectorAll("path")).toHaveLength(1);
  });

  it("uwzględnia rozmiar i etykietę dostępności", async () => {
    const element = await mount({ name: "check", size: "16", label: "Gotowe" });
    const svg = element.shadowRoot?.querySelector("svg");
    expect(svg?.getAttribute("width")).toBe("16");
    expect(svg?.getAttribute("role")).toBe("img");
    expect(svg?.getAttribute("aria-label")).toBe("Gotowe");
    expect(svg?.hasAttribute("aria-hidden")).toBe(false);
  });

  it("nie rysuje niczego dla nieznanej nazwy", async () => {
    const element = await mount({ name: "missing-icon" });
    expect(element.shadowRoot?.querySelector("svg")).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
