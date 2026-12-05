// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/base.test.ts
// Responsibility:   Implements base.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { html, LitElement, render } from "lit";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ensureComponentStyles, inlineStyle, NxElement, type NxIconButton } from "../src/index.ts";
import {
  ariaTrue,
  attr,
  flag,
  renderIcon,
  shortcutConverter,
  tristateConverter,
} from "../src/base/template.ts";
import { registerHostDisplay } from "../src/base/styles.ts";
import { defineElement } from "../src/base/nx-element.ts";
import { mount, q, settle } from "./support/dom.ts";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("style współdzielone", () => {
  it("dołącza arkusze do dokumentu raz i rejestruje reguły układu elementów", async () => {
    const before = document.adoptedStyleSheets.length;
    await mount(`<nx-button>A</nx-button>`);
    await mount(`<nx-button>B</nx-button>`);
    expect(document.adoptedStyleSheets.length).toBeLessThanOrEqual(before + 2);
    const rules = document.adoptedStyleSheets
      .map((sheet) => [...sheet.cssRules].map((rule) => rule.cssText).join("\n"))
      .join("\n");
    expect(rules).toContain(".nx-button");
    expect(rules).toMatch(/nx-button\s*\{\s*display:\s*contents/);
    expect(rules).toMatch(/nx-menu-item\s*\{\s*display:\s*none/);
    expect(rules).not.toMatch(/^nx-stack\b/m);
  });

  it("aktualizuje arkusz układu przy późniejszej rejestracji elementu", () => {
    class Late extends NxElement {}
    registerHostDisplay("nx-late-test", "contents");
    defineElement("nx-late-test", Late, "contents");
    defineElement("nx-late-test", Late, null);
    const rules = document.adoptedStyleSheets
      .map((sheet) => [...sheet.cssRules].map((rule) => rule.cssText).join("\n"))
      .join("\n");
    expect(rules).toContain("nx-late-test");
  });

  it("wstawia element style, gdy przeglądarka nie zna adoptedStyleSheets", () => {
    vi.stubGlobal("CSSStyleSheet", undefined);
    const doc = document.implementation.createHTMLDocument("x");
    ensureComponentStyles(doc);
    ensureComponentStyles(doc);
    expect(doc.head.querySelectorAll("style")).toHaveLength(1);
    expect(doc.head.querySelector("style")?.textContent).toContain(".nx-button");
  });

  it("wstawia element style do cienia bez adoptedStyleSheets", () => {
    vi.stubGlobal("CSSStyleSheet", undefined);
    const shadow = document.createElement("div").attachShadow({ mode: "open" });
    ensureComponentStyles(shadow);
    expect(shadow.querySelector("style")?.textContent).toContain(".nx-card");
  });

  it("element w cieniu dostaje arkusze w tym cieniu", async () => {
    const host = document.createElement("div");
    document.body.append(host);
    const shadow = host.attachShadow({ mode: "open" });
    shadow.innerHTML = "<nx-kbd keys='K'></nx-kbd>";
    await settle(shadow.firstElementChild as Element);
    expect(shadow.adoptedStyleSheets.length).toBeGreaterThan(0);
  });
});

describe("NxElement", () => {
  class Probe extends NxElement {
    override render() {
      return html`<div class="a">${this.slotted()}</div>
        <div class="b">${this.slotted("extra")}</div>`;
    }
    ping(detail: unknown): boolean {
      return this.emit("nx-ping", detail);
    }
    has(name?: string): boolean {
      return this.hasSlotted(name);
    }
  }
  defineElement("nx-probe", Probe);

  it("zbiera dzieci przy pierwszym podłączeniu i rozdziela je według atrybutu slot", async () => {
    const element = (await mount(
      `<nx-probe>tekst <b slot="extra">dodatek</b><i>treść</i></nx-probe>`,
    )) as Probe;
    expect(q(element, ".a").textContent).toContain("tekst");
    expect(q(element, ".a i").textContent).toBe("treść");
    expect(q(element, ".b b").textContent).toBe("dodatek");
    expect(element.has()).toBe(true);
    expect(element.has("extra")).toBe(true);
    expect(element.has("brak")).toBe(false);
  });

  it("nie zbiera ponownie dzieci po przeniesieniu elementu w drzewie", async () => {
    const element = (await mount(`<nx-probe><i>treść</i></nx-probe>`)) as Probe;
    const parent = element.parentElement as HTMLElement;
    element.remove();
    parent.append(element);
    await settle(element);
    expect(element.querySelectorAll(".a i")).toHaveLength(1);
  });

  it("białe znaki nie liczą się jako treść", async () => {
    const element = (await mount(`<nx-probe>   </nx-probe>`)) as Probe;
    expect(element.has()).toBe(false);
  });

  it("zdarzenie nx-* bąbelkuje, jest anulowalne i niesie dane", async () => {
    const element = (await mount(`<nx-probe></nx-probe>`)) as Probe;
    const seen: unknown[] = [];
    document.body.addEventListener("nx-ping", (event) => {
      seen.push((event as CustomEvent).detail);
      event.preventDefault();
    });
    expect(element.ping({ a: 1 })).toBe(false);
    expect(seen).toEqual([{ a: 1 }]);
  });

  it("fokus bez kontrolki trafia na sam element, a z opóźnioną kontrolką po jej narysowaniu", async () => {
    const element = (await mount(`<nx-probe></nx-probe>`)) as Probe;
    let owner: object = Object.getPrototypeOf(NxElement.prototype) as object;
    while (!Object.hasOwn(owner, "focus")) owner = Object.getPrototypeOf(owner) as object;
    const native = vi.spyOn(owner as HTMLElement, "focus");
    element.focus();
    expect(native).toHaveBeenCalledTimes(1);
    native.mockRestore();
    const late = document.createElement("nx-icon-button") as NxIconButton;
    late.icon = "close";
    late.label = "Zamknij";
    document.body.append(late);
    late.focus();
    await settle(late);
    expect(document.activeElement).toBe(late.querySelector("button"));
  });
});

describe("pomocniki szablonów", () => {
  it("atrybuty opcjonalne znikają przy wartościach pustych", () => {
    expect(attr(undefined)).not.toBe("");
    expect(attr("")).toBe(attr(null));
    expect(attr(3)).toBe("3");
    expect(flag(true)).toBe("");
    expect(flag(false)).not.toBe("");
    expect(ariaTrue(true)).toBe("true");
    expect(ariaTrue(false)).not.toBe("true");
  });

  it("renderIcon odróżnia nazwę ikony od innej treści", () => {
    const host = document.createElement("div");
    render(
      html`${renderIcon("check", 12)}|${renderIcon("missing-icon")}|${renderIcon("")}|${renderIcon(null)}|${renderIcon(undefined)}`,
      host,
    );
    expect(host.querySelector("nx-icon")?.getAttribute("size")).toBe("12");
    expect(host.textContent).toContain("missing-icon");
  });

  it("konwertery atrybutów skrótów i stanu trójwartościowego", () => {
    expect(shortcutConverter.fromAttribute("Ctrl, K")).toEqual(["Ctrl", "K"]);
    expect(shortcutConverter.fromAttribute(null)).toBeUndefined();
    expect(shortcutConverter.fromAttribute("")).toBeUndefined();
    expect(shortcutConverter.toAttribute(["A", "B"])).toBe("A,B");
    expect(shortcutConverter.toAttribute(undefined)).toBeNull();
    expect(tristateConverter.fromAttribute(null)).toBeUndefined();
    expect(tristateConverter.fromAttribute("false")).toBe(false);
    expect(tristateConverter.fromAttribute("")).toBe(true);
    expect(tristateConverter.toAttribute(undefined)).toBeNull();
    expect(tristateConverter.toAttribute(false)).toBe("false");
  });
});

describe("inlineStyle", () => {
  it("ustawia, zmienia i zdejmuje właściwości przez CSSOM", () => {
    const host = document.createElement("div");
    const draw = (styles: Record<string, string | number | null | undefined>) => {
      render(html`<span ${inlineStyle(styles)}></span>`, host);
    };
    draw({ "--a": 1, color: "red", "--skip": null, "--none": undefined });
    const span = q(host, "span", HTMLElement);
    expect(span.style.getPropertyValue("--a")).toBe("1");
    expect(span.style.getPropertyValue("color")).toBe("red");
    expect(span.style.getPropertyValue("--skip")).toBe("");
    draw({ "--a": 2 });
    expect(span.style.getPropertyValue("--a")).toBe("2");
    expect(span.style.getPropertyValue("color")).toBe("");
    expect(span.hasAttribute("style")).toBe(true);
  });

  it("działa wyłącznie jako dyrektywa elementu", () => {
    const host = document.createElement("div");
    expect(() => {
      render(html`<span class=${inlineStyle({})}></span>`, host);
    }).toThrow(/dyrektywa elementu/);
  });
});

describe("zgodność z Lit", () => {
  it("NxElement jest zwykłym LitElement", () => {
    expect(Object.getPrototypeOf(NxElement)).toBe(LitElement);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
