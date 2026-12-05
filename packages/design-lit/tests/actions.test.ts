// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/actions.test.ts
// Responsibility:   Implements actions.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import "../src/index.ts";
import type { NxButton, NxIconButton, NxTooltip } from "../src/index.ts";
import { click, key, listen, mount, q, settle } from "./support/dom.ts";

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("nx-button", () => {
  it("rysuje przycisk z klasami, wariantem i treścią z znacznika", async () => {
    const element = await mount(`<nx-button variant="primary" size="lg">Zapisz</nx-button>`);
    const button = q(element, "button.nx-button", HTMLButtonElement);
    expect(button.type).toBe("button");
    expect(button.dataset["variant"]).toBe("primary");
    expect(button.dataset["size"]).toBe("lg");
    expect(button.textContent.trim()).toBe("Zapisz");
  });

  it("przekazuje kliknięcie i typ submit", async () => {
    const element = await mount(`<nx-button type="submit" full-width>Wyślij</nx-button>`);
    const clicks = listen(element, "click");
    const button = q(element, "button", HTMLButtonElement);
    click(button);
    expect(clicks.events).toHaveLength(1);
    expect(button.type).toBe("submit");
    expect(button.hasAttribute("data-full-width")).toBe(true);
  });

  it("ignoruje kliknięcie przy wyłączeniu i ładowaniu, ale zostawia przycisk w tabulacji z powodem", async () => {
    const element = await mount(`<nx-button disabled>Usuń</nx-button>`);
    const clicks = listen(element, "click");
    click(q(element, "button"));
    expect(clicks.events).toHaveLength(0);
    expect(q(element, "button", HTMLButtonElement).disabled).toBe(true);

    (element as NxButton).disabledReason = "Brak uprawnień";
    await settle(element);
    const soft = q(element, "button", HTMLButtonElement);
    expect(soft.disabled).toBe(false);
    expect(soft.getAttribute("aria-disabled")).toBe("true");
    expect(q(element, "nx-tooltip").getAttribute("content")).toBe("Brak uprawnień");

    (element as NxButton).disabled = false;
    (element as NxButton).disabledReason = "";
    (element as NxButton).loading = true;
    (element as NxButton).loadingLabel = "Zapisuję";
    await settle(element);
    click(q(element, "button"));
    expect(clicks.events).toHaveLength(0);
    expect(q(element, "button").getAttribute("aria-busy")).toBe("true");
    expect(q(element, ".nx-spinner")).toBeTruthy();
    expect(element.textContent).toContain("Zapisuję");
  });

  it("pokazuje ikony i skrót klawiszowy z aria-keyshortcuts", async () => {
    const element = await mount(
      `<nx-button variant="primary" icon-start="plus" icon-end="chevron-down" shortcut="Ctrl,K">Dodaj</nx-button>`,
    );
    expect(element.querySelectorAll(".nx-button__icon nx-icon")).toHaveLength(2);
    const button = q(element, "button");
    expect(button.getAttribute("aria-keyshortcuts")).toBe("Control+K");
    expect(q(element, ".nx-kbd").dataset["variant"]).toBe("on-accent");
    expect(element.querySelectorAll(".nx-kbd__key")).toHaveLength(2);
  });

  it("zdejmuje skrót podczas ładowania i przekazuje fokus do przycisku", async () => {
    const element = await mount(`<nx-button shortcut="Esc" loading>Zatrzymaj</nx-button>`);
    expect(element.querySelector(".nx-kbd")).toBeNull();
    element.focus();
    expect(document.activeElement).toBe(q(element, "button"));
  });
});

describe("nx-icon-button", () => {
  it("ma nazwę dostępną, dymek i stan przełącznika", async () => {
    const element = await mount(
      `<nx-icon-button icon="settings" label="Ustawienia" pressed shortcut="Ctrl,,"></nx-icon-button>`,
    );
    const button = q(element, "button.nx-icon-button");
    expect(button.getAttribute("aria-label")).toBe("Ustawienia");
    expect(button.getAttribute("aria-pressed")).toBe("true");
    expect(button.dataset["pressed"]).toBe("true");
    expect(q(element, "nx-tooltip").getAttribute("content")).toBe("Ustawienia");
  });

  it("bez atrybutu pressed nie ustawia aria-pressed, a hide-tooltip pomija dymek", async () => {
    const element = await mount(
      `<nx-icon-button icon="close" label="Zamknij" hide-tooltip expanded controls="x"></nx-icon-button>`,
    );
    const button = q(element, "button");
    expect(button.hasAttribute("aria-pressed")).toBe(false);
    expect(button.getAttribute("aria-expanded")).toBe("true");
    expect(button.getAttribute("aria-controls")).toBe("x");
    expect(element.querySelector("nx-tooltip")).toBeNull();
  });

  it("ignoruje kliknięcie przy wyłączeniu i pokazuje spinner przy ładowaniu", async () => {
    const element = await mount(
      `<nx-icon-button icon="close" label="Zamknij" disabled></nx-icon-button>`,
    );
    const clicks = listen(element, "click");
    click(q(element, "button"));
    expect(clicks.events).toHaveLength(0);
    const target = element as NxIconButton;
    target.disabled = false;
    target.loading = true;
    target.disabledReason = "Trwa zapis";
    await settle(element);
    expect(q(element, ".nx-spinner")).toBeTruthy();
    expect(q(element, "nx-tooltip").getAttribute("content")).toBe("Trwa zapis");
  });
});

describe("nx-kbd", () => {
  it("rysuje klawisze i symbole macOS", async () => {
    vi.stubGlobal("navigator", { platform: "MacIntel" });
    const element = await mount(`<nx-kbd keys="Ctrl,Alt,K" variant="inverse"></nx-kbd>`);
    const keys = [...element.querySelectorAll(".nx-kbd__key")].map((item) => item.textContent);
    expect(keys).toEqual(["⌘", "⌥", "K"]);
    expect(q(element, ".nx-kbd").dataset["variant"]).toBe("inverse");
  });
});

describe("nx-tooltip", () => {
  async function tooltip(): Promise<NxTooltip> {
    const element = await mount(
      `<nx-tooltip content="Podpowiedź" delay-ms="100"><button>Cel</button></nx-tooltip>`,
    );
    return element as NxTooltip;
  }

  it("pokazuje dymek po zwłoce i podpina go do kontrolki", async () => {
    vi.useFakeTimers();
    const element = await tooltip();
    const anchor = q(element, ".nx-tooltip-anchor");
    anchor.dispatchEvent(new Event("pointerenter"));
    expect(element.querySelector("[role=tooltip]")).toBeNull();
    vi.advanceTimersByTime(100);
    await settle(element);
    const bubble = q(element, "[role=tooltip]");
    expect(bubble.textContent).toBe("Podpowiedź");
    expect(q(element, "button").getAttribute("aria-describedby")).toBe(bubble.id);
    anchor.dispatchEvent(new Event("pointerleave"));
    await settle(element);
    expect(element.querySelector("[role=tooltip]")).toBeNull();
    expect(q(element, "button").hasAttribute("aria-describedby")).toBe(false);
  });

  it("pokazuje dymek od razu przy fokusie, zamyka go klawiszem Esc i pokazuje skrót", async () => {
    const element = await tooltip();
    element.shortcut = ["Ctrl", "S"];
    q(element, "button").dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
    await settle(element);
    expect(q(element, ".nx-tooltip .nx-kbd")).toBeTruthy();
    key(q(element, "button"), "Escape");
    await settle(element);
    expect(element.querySelector("[role=tooltip]")).toBeNull();
  });

  it("kolejny dymek tuż po zamknięciu poprzedniego pojawia się bez zwłoki", async () => {
    vi.useFakeTimers();
    document.documentElement.style.setProperty("--nx-delay-tooltip-skip", "500ms");
    const first = await tooltip();
    q(first, "button").dispatchEvent(new FocusEvent("focusin", { bubbles: true }));
    await settle(first);
    q(first, "button").dispatchEvent(new FocusEvent("focusout", { bubbles: true }));
    const second = await tooltip();
    q(second, ".nx-tooltip-anchor").dispatchEvent(new Event("pointerenter"));
    await settle(second);
    expect(second.querySelector("[role=tooltip]")).toBeTruthy();
    document.documentElement.style.removeProperty("--nx-delay-tooltip-skip");
  });

  it("zatrzymuje odliczanie po odłączeniu elementu", async () => {
    vi.useFakeTimers();
    const element = await tooltip();
    q(element, ".nx-tooltip-anchor").dispatchEvent(new Event("pointerenter"));
    element.remove();
    vi.advanceTimersByTime(500);
    expect(element.querySelector("[role=tooltip]")).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
