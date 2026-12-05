// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/fields.test.ts
// Responsibility:   Implements fields.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { describe, expect, it } from "vitest";
import "../src/index.ts";
import type {
  NxCheckbox,
  NxOneTimeCodeField,
  NxPasswordField,
  NxSelect,
  NxSwitch,
  NxTextarea,
  NxTextField,
  SwitchChangeDetail,
} from "../src/index.ts";
import { click, input, key, listen, mount, q, settle } from "./support/dom.ts";

describe("nx-field", () => {
  it("opisuje kontrolkę etykietą, opisem i błędem", async () => {
    const element = await mount(
      `<nx-field control-id="a" label="Nazwa" description="Pomoc" error="Błąd" optional><input id="a" /></nx-field>`,
    );
    expect(q(element, "label").getAttribute("for")).toBe("a");
    expect(q(element, "#a-description").textContent).toBe("Pomoc");
    expect(q(element, "#a-error").textContent).toContain("Błąd");
    expect(q(element, ".nx-field__optional").textContent).toBe("opcjonalne");
    expect(element.querySelector("input#a")).toBeTruthy();
  });

  it("ukrywa etykietę wzrokowo, zostawia ją dla czytników i przyjmuje dodatek w nagłówku", async () => {
    const element = await mount(
      `<nx-field control-id="b" label="Kod" hide-label width="auto"><span slot="label-aside">3 / 5</span><input id="b" /></nx-field>`,
    );
    expect(q(element, ".nx-field__header").classList.contains("nx-visually-hidden")).toBe(true);
    expect(q(element, ".nx-field").dataset["width"]).toBe("auto");
    expect(q(element, ".nx-field__header").textContent).toContain("3 / 5");
  });
});

describe("nx-text-field", () => {
  it("rysuje natywne pole w drzewie światła z atrybutami dla menedżerów haseł", async () => {
    const element = await mount(
      `<nx-text-field label="E-mail" type="email" name="email" autocomplete="username" inputmode="email" enterkeyhint="next" placeholder="a@b.pl" required></nx-text-field>`,
    );
    const field = q(element, "input.nx-input__control", HTMLInputElement);
    expect(field.type).toBe("email");
    expect(field.getAttribute("autocomplete")).toBe("username");
    expect(field.getAttribute("inputmode")).toBe("email");
    expect(field.getAttribute("enterkeyhint")).toBe("next");
    expect(field.required).toBe(true);
    expect(element.shadowRoot).toBeNull();
    expect(q(element, "label").getAttribute("for")).toBe(field.id);
  });

  it("zgłasza nx-change z wartością i utrzymuje ją w elemencie", async () => {
    const element = (await mount(`<nx-text-field label="Imię"></nx-text-field>`)) as NxTextField;
    const changes = listen<string>(element, "nx-change");
    input(q(element, "input", HTMLInputElement), "Ala");
    expect(changes.details).toEqual(["Ala"]);
    expect(element.value).toBe("Ala");
  });

  it("przywraca wartość z właściwości, gdy aplikacja ją odrzuci", async () => {
    const element = (await mount(
      `<nx-text-field label="Imię" value="x"></nx-text-field>`,
    )) as NxTextField;
    element.value = "y";
    await settle(element);
    expect(q(element, "input", HTMLInputElement).value).toBe("y");
    q(element, "input", HTMLInputElement).value = "z";
    element.requestUpdate();
    await settle(element);
    expect(q(element, "input", HTMLInputElement).value).toBe("y");
  });

  it("pokazuje błąd i wiąże go z kontrolką", async () => {
    const element = await mount(
      `<nx-text-field label="Hasło" description="Min. 8 znaków" error="Za krótkie" extra-described-by="licznik"></nx-text-field>`,
    );
    const field = q(element, "input");
    expect(field.getAttribute("aria-invalid")).toBe("true");
    expect(field.getAttribute("aria-describedby")).toBe(
      `${field.id}-description ${field.id}-error licznik`,
    );
    expect(q(element, ".nx-input").dataset["invalid"]).toBe("true");
  });

  it("czyści pole przyciskiem tylko gdy jest czego czyścić", async () => {
    const element = (await mount(
      `<nx-text-field label="Szukaj" clearable icon-start="search" value="abc"></nx-text-field>`,
    )) as NxTextField;
    const changes = listen<string>(element, "nx-change");
    expect(q(element, ".nx-input__icon nx-icon")).toBeTruthy();
    const clear = q(element, "nx-icon-button");
    expect(clear.getAttribute("label")).toBe("Wyczyść: Szukaj");
    click(q(clear, "button"));
    expect(changes.details).toEqual([""]);
    await settle(element);
    expect(element.querySelector("nx-icon-button")).toBeNull();
  });

  it("nie pokazuje czyszczenia dla pola tylko do odczytu i wyłączonego", async () => {
    const element = await mount(
      `<nx-text-field label="A" clearable readonly value="abc"></nx-text-field>`,
    );
    expect(element.querySelector("nx-icon-button")).toBeNull();
    expect(q(element, ".nx-input").dataset["readonly"]).toBe("true");
    const other = await mount(`<nx-text-field label="B" disabled code></nx-text-field>`);
    expect(q(other, ".nx-input").dataset["disabled"]).toBe("true");
    expect(q(other, "input").hasAttribute("data-code")).toBe(true);
  });

  it("przekazuje fokus do natywnego pola", async () => {
    const element = await mount(`<nx-text-field label="A"></nx-text-field>`);
    element.focus();
    expect(document.activeElement).toBe(q(element, "input"));
  });
});

describe("nx-password-field", () => {
  it("podpowiada hasło bieżące, wyłącza poprawki i pokazuje hasło przyciskiem", async () => {
    const element = (await mount(
      `<nx-password-field label="Hasło"></nx-password-field>`,
    )) as NxPasswordField;
    const field = q(element, "input", HTMLInputElement);
    expect(field.type).toBe("password");
    expect(field.getAttribute("autocomplete")).toBe("current-password");
    expect(field.getAttribute("autocapitalize")).toBe("off");
    expect(field.getAttribute("spellcheck")).toBe("false");
    const toggle = q(element, "nx-icon-button");
    expect(toggle.getAttribute("label")).toBe("Pokaż hasło");
    click(q(toggle, "button"));
    await settle(element);
    expect(q(element, "input", HTMLInputElement).type).toBe("text");
    expect(q(element, "nx-icon-button").getAttribute("label")).toBe("Ukryj hasło");
  });

  it("przyjmuje nowe hasło z atrybutu autocomplete", async () => {
    const element = await mount(
      `<nx-password-field label="Hasło" autocomplete="new-password"></nx-password-field>`,
    );
    expect(q(element, "input").getAttribute("autocomplete")).toBe("new-password");
  });
});

describe("nx-one-time-code-field", () => {
  it("przepuszcza same cyfry i obcina do długości kodu", async () => {
    const element = (await mount(
      `<nx-one-time-code-field label="Kod" length="6"></nx-one-time-code-field>`,
    )) as NxOneTimeCodeField;
    const changes = listen<string>(element, "nx-change");
    const field = q(element, "input", HTMLInputElement);
    input(field, "12 34-56 78");
    expect(changes.details).toEqual(["123456"]);
    expect(field.value).toBe("123456");
    expect(field.getAttribute("autocomplete")).toBe("one-time-code");
    expect(field.getAttribute("inputmode")).toBe("numeric");
    expect(field.getAttribute("maxlength")).toBe("6");
    expect(field.getAttribute("pattern")).toBe("[0-9]{6}");
    expect(q(element, ".nx-field").classList.contains("nx-one-time-code")).toBe(true);
  });
});

describe("nx-textarea", () => {
  it("rysuje pole z licznikiem, ostrzega od 90% i zgłasza przekroczenie", async () => {
    const element = (await mount(
      `<nx-textarea label="Opis" maxlength="10" min-rows="2" max-rows="6"></nx-textarea>`,
    )) as NxTextarea;
    const area = q(element, "textarea", HTMLTextAreaElement);
    expect(area.getAttribute("rows")).toBe("2");
    expect(area.style.getPropertyValue("--nx-textarea-max-rows")).toBe("6");
    expect(q(element, ".nx-field__counter").textContent).toContain("0 / 10");
    input(area, "123456789");
    await settle(element);
    expect(q(element, ".nx-field__counter").dataset["level"]).toBe("warning");
    expect(q(element, ".nx-field__counter").getAttribute("aria-live")).toBe("polite");
    input(area, "12345678901");
    await settle(element);
    expect(q(element, ".nx-field__counter").dataset["level"]).toBe("danger");
    expect(q(element, ".nx-field__error").textContent).toContain("Skróć tekst o 1 znaków.");
    expect(area.getAttribute("aria-invalid")).toBe("true");
  });

  it("zgłasza nx-submit po Ctrl+Enter i ⌘+Enter, ale nie po samym Enter", async () => {
    const element = await mount(`<nx-textarea label="Wiadomość" optional></nx-textarea>`);
    const submits = listen(element, "nx-submit");
    const area = q(element, "textarea");
    key(area, "Enter");
    key(area, "Enter", { ctrlKey: true });
    key(area, "Enter", { metaKey: true });
    expect(submits.events).toHaveLength(2);
    expect(element.querySelector(".nx-field__counter")).toBeNull();
    element.focus();
    expect(document.activeElement).toBe(area);
  });

  it("odświeża wartość z właściwości", async () => {
    const element = (await mount(`<nx-textarea label="A" value="a"></nx-textarea>`)) as NxTextarea;
    element.value = "b";
    await settle(element);
    expect(q(element, "textarea", HTMLTextAreaElement).value).toBe("b");
  });
});

describe("nx-checkbox", () => {
  it("przełącza stan, zgłasza nx-change i ustawia ARIA", async () => {
    const element = (await mount(
      `<nx-checkbox description="Opis" error="Błąd" described-by="x">Regulamin</nx-checkbox>`,
    )) as NxCheckbox;
    const changes = listen<{ checked: boolean }>(element, "nx-change");
    const box = q(element, "button[role=checkbox]");
    expect(box.getAttribute("aria-checked")).toBe("false");
    expect(box.getAttribute("aria-invalid")).toBe("true");
    expect(box.getAttribute("aria-describedby")).toContain("-description x");
    click(box);
    await settle(element);
    expect(changes.details).toEqual([{ checked: true }]);
    expect(q(element, "button[role=checkbox]").getAttribute("aria-checked")).toBe("true");
    expect(q(element, "label").textContent).toBe("Regulamin");
    expect(q(element, ".nx-checkbox__error").textContent).toBe("Błąd");
  });

  it("stan mieszany po kliknięciu staje się zaznaczony; anulowanie zostawia stan bez zmian", async () => {
    const element = (await mount(
      `<nx-checkbox mixed accessible-name="Wszystkie"></nx-checkbox>`,
    )) as NxCheckbox;
    const box = q(element, "button");
    expect(box.getAttribute("aria-checked")).toBe("mixed");
    expect(box.getAttribute("aria-label")).toBe("Wszystkie");
    element.addEventListener("nx-change", (event) => {
      event.preventDefault();
    });
    click(box);
    await settle(element);
    expect(element.mixed).toBe(true);
    expect(element.checked).toBe(false);
  });

  it("nie przełącza wyłączonego pola i przekazuje fokus", async () => {
    const element = await mount(`<nx-checkbox label="A" disabled></nx-checkbox>`);
    expect(q(element, "button", HTMLButtonElement).disabled).toBe(true);
    const enabled = (await mount(`<nx-checkbox label="B"></nx-checkbox>`)) as NxCheckbox;
    enabled.focus();
    expect(document.activeElement).toBe(q(enabled, "button"));
  });
});

describe("nx-switch", () => {
  it("przełącza ustawienie i pokazuje opis", async () => {
    const element = (await mount(
      `<nx-switch label="Powiadomienia" description="E-mail"></nx-switch>`,
    )) as NxSwitch;
    const changes = listen<SwitchChangeDetail>(element, "nx-change");
    const track = q(element, "button[role=switch]");
    expect(track.getAttribute("aria-describedby")).toContain("description");
    click(track);
    await settle(element);
    expect(changes.details[0]?.checked).toBe(true);
    expect(q(element, "button").getAttribute("aria-checked")).toBe("true");
    element.focus();
    expect(document.activeElement).toBe(q(element, "button"));
  });

  it("pokazuje zapisywanie do rozstrzygnięcia obietnicy i blokuje kolejne kliknięcia", async () => {
    const element = (await mount(`<nx-switch label="A"></nx-switch>`)) as NxSwitch;
    let finish: () => void = () => undefined;
    element.addEventListener("nx-change", (event) => {
      (event as CustomEvent<SwitchChangeDetail>).detail.waitUntil(
        new Promise<void>((resolve) => {
          finish = resolve;
        }),
      );
    });
    const changes = listen(element, "nx-change");
    click(q(element, "button"));
    await settle(element);
    expect(q(element, "button").getAttribute("aria-busy")).toBe("true");
    expect(q(element, ".nx-spinner")).toBeTruthy();
    click(q(element, "button"));
    expect(changes.events).toHaveLength(1);
    finish();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await settle(element);
    expect(q(element, "button").hasAttribute("aria-busy")).toBe(false);
  });

  it("nie zmienia wyłączonego przełącznika ani gdy zdarzenie anulowano", async () => {
    const element = (await mount(`<nx-switch label="A" disabled></nx-switch>`)) as NxSwitch;
    const changes = listen(element, "nx-change");
    click(q(element, "button"));
    expect(changes.events).toHaveLength(0);
    element.disabled = false;
    element.addEventListener("nx-change", (event) => {
      event.preventDefault();
    });
    click(q(element, "button"));
    expect(element.checked).toBe(false);
  });
});

describe("nx-select", () => {
  const options = [
    { value: "a", label: "Alfa", description: "pierwsza", icon: "home" },
    { value: "b", label: "Beta", disabled: true },
    { value: "c", label: "Gamma" },
  ];

  async function select(extra = ""): Promise<NxSelect> {
    const element = (await mount(`<nx-select label="Litera" ${extra}></nx-select>`)) as NxSelect;
    element.options = options;
    await settle(element);
    return element;
  }

  it("pokazuje tekst zastępczy, otwiera listę i wybiera pozycję kliknięciem", async () => {
    const element = await select();
    const trigger = q(element, "button[role=combobox]");
    expect(q(element, ".nx-select__value").hasAttribute("data-placeholder")).toBe(true);
    const changes = listen<string>(element, "nx-change");
    click(trigger);
    await settle(element);
    expect(trigger.getAttribute("aria-expanded")).toBe("true");
    expect(element.querySelectorAll("[role=option]")).toHaveLength(3);
    const choice = element.querySelectorAll<HTMLElement>("[role=option]")[2] as HTMLElement;
    choice.dispatchEvent(new MouseEvent("mouseenter"));
    choice.dispatchEvent(new MouseEvent("mousedown", { cancelable: true, bubbles: true }));
    click(choice);
    await settle(element);
    expect(changes.details).toEqual(["c"]);
    expect(q(element, ".nx-select__value").textContent).toBe("Gamma");
    expect(element.querySelector("[role=listbox]")).toBeNull();
  });

  it("nie wybiera pozycji wyłączonej", async () => {
    const element = await select();
    click(q(element, "button"));
    await settle(element);
    const disabled = element.querySelectorAll<HTMLElement>("[role=option]")[1] as HTMLElement;
    disabled.dispatchEvent(new MouseEvent("mouseenter"));
    const changes = listen(element, "nx-change");
    click(disabled);
    expect(changes.events).toHaveLength(0);
  });

  it("obsługuje klawiaturę: strzałki z pominięciem wyłączonych, Enter, litera, Esc", async () => {
    const element = await select();
    const trigger = q(element, "button");
    key(trigger, "ArrowDown");
    await settle(element);
    expect(element.querySelector("[role=listbox]")).toBeTruthy();
    key(trigger, "ArrowDown");
    await settle(element);
    expect(trigger.getAttribute("aria-activedescendant")).toContain("option-2");
    key(trigger, "ArrowUp");
    await settle(element);
    expect(trigger.getAttribute("aria-activedescendant")).toContain("option-0");
    key(trigger, "g");
    await settle(element);
    expect(trigger.getAttribute("aria-activedescendant")).toContain("option-2");
    key(trigger, "Escape");
    await settle(element);
    expect(element.querySelector("[role=listbox]")).toBeNull();
    key(trigger, " ");
    await settle(element);
    const changes = listen<string>(element, "nx-change");
    key(trigger, "Enter");
    await settle(element);
    expect(changes.details).toEqual(["a"]);
  });

  it("zamyka listę po kliknięciu poza elementem i ignoruje klawisze, gdy jest wyłączony", async () => {
    const element = await select();
    click(q(element, "button"));
    await settle(element);
    document.body.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
    await settle(element);
    expect(element.querySelector("[role=listbox]")).toBeNull();
    element.disabled = true;
    await settle(element);
    key(q(element, "button"), "ArrowDown");
    await settle(element);
    expect(element.querySelector("[role=listbox]")).toBeNull();
    element.focus();
  });

  it("otwiera listę nad polem, gdy pod nim brakuje miejsca", async () => {
    const element = await select();
    const trigger = q(element, ".nx-select__trigger");
    trigger.getBoundingClientRect = () => ({ top: 700, bottom: 740 }) as DOMRect;
    Object.defineProperty(window, "innerHeight", { value: 768, configurable: true });
    click(trigger);
    await settle(element);
    expect(q(element, "[role=listbox]").dataset["placement"]).toBe("top");
    expect(q(element, "[role=listbox]").style.getPropertyValue("--nx-select-max-height")).not.toBe(
      "",
    );
  });

  it("uwzględnia przycinający kontener przodka i wartość początkową", async () => {
    const host = document.createElement("div");
    host.style.overflowY = "auto";
    document.body.append(host);
    const element = document.createElement("nx-select") as NxSelect;
    element.label = "Litera";
    element.value = "c";
    element.options = options;
    element.error = "Wybierz";
    host.append(element);
    await settle(element);
    click(q(element, "button"));
    await settle(element);
    expect(q(element, "[role=option][aria-selected=true]").textContent).toContain("Gamma");
    expect(q(element, ".nx-select__check")).toBeTruthy();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
