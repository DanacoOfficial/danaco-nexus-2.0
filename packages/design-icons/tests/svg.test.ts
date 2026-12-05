// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/tests/svg.test.ts
// Responsibility:   Implements svg.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { parseSvg, renderNodes, toCamelCaseAttribute, toPascalCase } from "../src/svg.ts";

const sample =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M4 12h16"/><circle cx="12" cy="12" r="2" fill="currentColor" stroke="none"/></svg>\n';

describe("parseSvg", () => {
  it("czyta viewBox i elementy rysunku", () => {
    expect(parseSvg(sample)).toEqual({
      viewBox: "0 0 24 24",
      nodes: [
        ["path", { d: "M4 12h16" }],
        ["circle", { cx: "12", cy: "12", r: "2", fill: "currentColor", stroke: "none" }],
      ],
    });
  });

  it("odrzuca plik bez elementu svg", () => {
    expect(() => parseSvg("<div/>")).toThrow("pojedynczego elementu głównego");
  });

  it("odrzuca elementy spoza listy dozwolonych", () => {
    expect(() => parseSvg('<svg viewBox="0 0 24 24"><g><path d="M0 0"/></g></svg>')).toThrow(
      "Nieobsługiwany element",
    );
    expect(() => parseSvg('<svg viewBox="0 0 24 24"><text x="1"/></svg>')).toThrow(
      "Nieobsługiwany element",
    );
  });

  it("zwraca pusty viewBox, gdy go brak", () => {
    expect(parseSvg('<svg xmlns="x"><path d="M0 0"/></svg>').viewBox).toBe("");
  });
});

describe("renderNodes", () => {
  it("odtwarza znaczniki i zabezpiecza wartości atrybutów", () => {
    expect(renderNodes([["path", { d: 'a"b&c<d' }]])).toBe('<path d="a&quot;b&amp;c&lt;d"/>');
    expect(renderNodes(parseSvg(sample).nodes)).toBe(
      '<path d="M4 12h16"/><circle cx="12" cy="12" r="2" fill="currentColor" stroke="none"/>',
    );
  });
});

describe("nazwy", () => {
  it("zamienia nazwy z myślnikami na PascalCase i camelCase", () => {
    expect(toPascalCase("agent-network")).toBe("AgentNetwork");
    expect(toPascalCase("qr")).toBe("Qr");
    expect(toCamelCaseAttribute("stroke-dasharray")).toBe("strokeDasharray");
    expect(toCamelCaseAttribute("d")).toBe("d");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
