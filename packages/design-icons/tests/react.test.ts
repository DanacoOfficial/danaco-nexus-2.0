// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/tests/react.test.ts
// Responsibility:   Implements react.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { iconNames } from "../src/names.ts";
import * as components from "../src/react/index.ts";

const { Icon, IconAgent, IconAgentNetwork, IconCheck } = components;

describe("komponenty React", () => {
  it("eksportuje komponent Icon<Nazwa> dla każdej ikony", () => {
    const exported = Object.keys(components).filter((key) => /^Icon[A-Z]/.test(key));
    expect(exported).toHaveLength(iconNames.length);
    expect(IconAgentNetwork.displayName).toBe("IconAgentNetwork");
  });

  it("renderuje ikonę ozdobną ukrytą dla czytników ekranu", () => {
    const html = renderToStaticMarkup(createElement(IconCheck));
    expect(html).toContain('viewBox="0 0 24 24"');
    expect(html).toContain('stroke="currentColor"');
    expect(html).toContain('stroke-width="2"');
    expect(html).toContain('width="24"');
    expect(html).toContain('aria-hidden="true"');
    expect(html).not.toContain("<title>");
  });

  it("z podanym tytułem renderuje ikonę z rolą img", () => {
    const html = renderToStaticMarkup(createElement(IconCheck, { title: "Gotowe", size: 16 }));
    expect(html).toContain('role="img"');
    expect(html).toContain("<title>Gotowe</title>");
    expect(html).toContain('width="16"');
    expect(html).not.toContain("aria-hidden");
  });

  it("zachowuje atrybuty elementów rysunku, np. wypełnione punkty", () => {
    const html = renderToStaticMarkup(createElement(IconAgent));
    expect(html).toContain('<circle cx="12" cy="11.5" r="2" fill="currentColor" stroke="none">');
  });

  it("przekazuje dodatkowe atrybuty do elementu svg", () => {
    const html = renderToStaticMarkup(createElement(IconCheck, { className: "ikona" }));
    expect(html).toContain('class="ikona"');
  });

  it("Icon wyświetla ikonę po nazwie, a nieznaną nazwę pomija", () => {
    expect(renderToStaticMarkup(createElement(Icon, { name: "check" }))).toBe(
      renderToStaticMarkup(createElement(IconCheck)),
    );
    expect(renderToStaticMarkup(createElement(Icon, { name: "missing-icon" }))).toBe("");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
