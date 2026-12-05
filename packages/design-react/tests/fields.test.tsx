// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/fields.test.tsx
// Responsibility:   Implements fields.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import {
  Checkbox,
  Field,
  OneTimeCodeField,
  PasswordField,
  Select,
  Switch,
  TextField,
  Textarea,
  describedBy,
} from "../src/index.ts";
import { click, fire, key, mount, q, qa, typeInto } from "./support/dom.tsx";

function Controlled({ initial = "", ...props }: { initial?: string } & Record<string, unknown>) {
  const [value, setValue] = useState(initial);
  return <TextField label="Imię" value={value} onChange={setValue} {...props} />;
}

describe("Field i describedBy", () => {
  it("składa identyfikatory opisu i błędu", () => {
    expect(describedBy("a")).toBeUndefined();
    expect(describedBy("a", "opis", "błąd", "inne")).toBe("a-description a-error inne");
  });

  it("renderuje etykietę, znacznik opcjonalności, opis i błąd", () => {
    mount(
      <Field id="x" label="Nazwa" optional description="Pomoc" error="Za krótka" width="auto">
        <input id="x" />
      </Field>,
    );
    expect(q("label").getAttribute("for")).toBe("x");
    expect(q(".nx-field__optional").textContent).toBe("opcjonalne");
    expect(q("#x-description").textContent).toBe("Pomoc");
    expect(q("#x-error").textContent).toContain("Za krótka");
    expect(q(".nx-field").getAttribute("data-width")).toBe("auto");
  });

  it("ukrywa etykietę wzrokowo i zastępuje znacznik dodatkiem", () => {
    mount(
      <Field id="y" label="Szukaj" hideLabel labelAside={<b>3/5</b>}>
        <input id="y" />
      </Field>,
    );
    expect(q(".nx-field__header").className).toContain("nx-visually-hidden");
    expect(q("b").textContent).toBe("3/5");
  });
});

describe("TextField", () => {
  it("przekazuje autocomplete, inputmode i enterkeyhint do natywnego input", () => {
    mount(<Controlled autoComplete="email" inputMode="email" enterKeyHint="send" type="email" />);
    const input = q("input", HTMLInputElement);
    expect(input.getAttribute("autocomplete")).toBe("email");
    expect(input.getAttribute("inputmode")).toBe("email");
    expect(input.getAttribute("enterkeyhint")).toBe("send");
    expect(input.type).toBe("email");
    expect(input.parentElement?.className).toBe("nx-input");
    expect(input.closest(".nx-field")).toBeTruthy();
  });

  it("aktualizuje wartość i czyści ją przyciskiem", () => {
    mount(<Controlled initial="Ala" clearable iconStart={<i />} />);
    typeInto(q("input", HTMLInputElement), "Ola");
    expect(q("input", HTMLInputElement).value).toBe("Ola");
    click(q("button[aria-label='Wyczyść: Imię']"));
    expect(q("input", HTMLInputElement).value).toBe("");
    expect(qa("button")).toHaveLength(0);
  });

  it("oznacza błąd, tylko do odczytu i wyłączenie", () => {
    mount(
      <>
        <Controlled error="Błąd" code />
        <TextField label="B" value="x" onChange={() => undefined} readOnly clearable />
        <TextField label="C" value="x" onChange={() => undefined} disabled />
      </>,
    );
    const inputs = qa("input", HTMLInputElement);
    expect(inputs[0]?.getAttribute("aria-invalid")).toBe("true");
    expect(inputs[0]?.getAttribute("aria-describedby")).toContain("-error");
    expect(inputs[0]?.hasAttribute("data-code")).toBe(true);
    expect(qa(".nx-input")[1]?.getAttribute("data-readonly")).toBe("true");
    expect(qa(".nx-input")[2]?.getAttribute("data-disabled")).toBe("true");
    expect(qa("button")).toHaveLength(0);
  });
});

describe("PasswordField", () => {
  it("ma autocomplete hasła i przycisk Pokaż hasło, a wklejanie nie jest anulowane", () => {
    function Wrapper() {
      const [value, setValue] = useState("");
      return (
        <PasswordField
          label="Hasło"
          value={value}
          onChange={setValue}
          autoComplete="new-password"
        />
      );
    }
    mount(<Wrapper />);
    const input = q("input", HTMLInputElement);
    expect(input.type).toBe("password");
    expect(input.getAttribute("autocomplete")).toBe("new-password");
    const paste = new Event("paste", { bubbles: true, cancelable: true });
    fire(input, paste);
    expect(paste.defaultPrevented).toBe(false);
    const toggle = q("button");
    expect(toggle.getAttribute("aria-label")).toBe("Pokaż hasło");
    click(toggle);
    expect(q("input", HTMLInputElement).type).toBe("text");
    expect(q("button").getAttribute("aria-label")).toBe("Ukryj hasło");
    expect(q("button").getAttribute("aria-pressed")).toBe("true");
  });

  it("domyślnie podpowiada obecne hasło", () => {
    mount(<PasswordField label="Hasło" value="" onChange={() => undefined} />);
    expect(q("input").getAttribute("autocomplete")).toBe("current-password");
  });
});

describe("OneTimeCodeField", () => {
  it("ma podpowiedź one-time-code, klawiaturę numeryczną i filtruje do cyfr", () => {
    const onChange = vi.fn();
    mount(<OneTimeCodeField label="Kod" value="" onChange={onChange} length={6} />);
    const input = q("input", HTMLInputElement);
    expect(input.getAttribute("autocomplete")).toBe("one-time-code");
    expect(input.getAttribute("inputmode")).toBe("numeric");
    expect(input.getAttribute("enterkeyhint")).toBe("done");
    expect(input.getAttribute("maxlength")).toBe("6");
    expect(input.getAttribute("pattern")).toBe("[0-9]{6}");
    typeInto(input, "12 34-56789");
    expect(onChange).toHaveBeenCalledWith("123456");
  });
});

describe("Textarea", () => {
  function Area(props: Record<string, unknown>) {
    const [value, setValue] = useState("abc");
    return <Textarea label="Opis" value={value} onChange={setValue} {...props} />;
  }

  it("liczy znaki, ostrzega od 90% limitu i zgłasza przekroczenie", () => {
    mount(<Area maxLength={10} />);
    expect(q(".nx-field__counter").textContent).toBe("3 / 10");
    expect(q(".nx-field__counter").getAttribute("data-level")).toBeNull();
    typeInto(q("textarea", HTMLTextAreaElement), "123456789");
    expect(q(".nx-field__counter").getAttribute("data-level")).toBe("warning");
    expect(q(".nx-field__counter").getAttribute("aria-live")).toBe("polite");
    typeInto(q("textarea", HTMLTextAreaElement), "123456789012");
    expect(q(".nx-field__counter").getAttribute("data-level")).toBe("danger");
    expect(q(".nx-field__error").textContent).toContain("Skróć tekst o 2 znaków.");
  });

  it("Ctrl+Enter zatwierdza, a zwykły Enter nie", () => {
    const onSubmit = vi.fn();
    mount(<Area onSubmit={onSubmit} minRows={2} maxRows={4} error="Błąd" optional />);
    const area = q("textarea");
    key(area, "Enter");
    expect(onSubmit).not.toHaveBeenCalled();
    key(area, "Enter", { ctrlKey: true });
    key(area, "Enter", { metaKey: true });
    expect(onSubmit).toHaveBeenCalledTimes(2);
    expect(area.style.getPropertyValue("--nx-textarea-min-rows")).toBe("2");
    expect(area.getAttribute("aria-invalid")).toBe("true");
  });
});

describe("Checkbox", () => {
  it("przełącza stan, obsługuje stan mieszany, opis i błąd", () => {
    const onChange = vi.fn();
    mount(
      <Checkbox
        checked={false}
        onChange={onChange}
        label="Zgoda"
        description="Opis"
        error="Wymagane"
      />,
    );
    const box = q("[role=checkbox]");
    expect(box.getAttribute("aria-checked")).toBe("false");
    expect(box.getAttribute("aria-invalid")).toBe("true");
    click(box);
    expect(onChange).toHaveBeenCalledWith(true);
    click(q("label"));
    expect(onChange).toHaveBeenCalledTimes(2);
  });

  it("stan mieszany po kliknięciu przechodzi do zaznaczonego, a zaznaczony do niezaznaczonego", () => {
    const onChange = vi.fn();
    mount(
      <>
        <Checkbox
          checked="mixed"
          onChange={onChange}
          ariaLabel="Wszystkie"
          describedBy="x"
          invalid
        />
        <Checkbox checked onChange={onChange} ariaLabel="Jeden" disabled />
      </>,
    );
    const [mixed, checked] = qa("[role=checkbox]");
    expect(mixed?.getAttribute("aria-checked")).toBe("mixed");
    expect(mixed?.getAttribute("aria-label")).toBe("Wszystkie");
    expect(mixed?.getAttribute("aria-describedby")).toBe("x");
    click(mixed as Element);
    expect(onChange).toHaveBeenLastCalledWith(true);
    expect(checked?.hasAttribute("disabled")).toBe(true);
  });
});

describe("Switch", () => {
  it("przełącza natychmiast", () => {
    const onChange = vi.fn();
    mount(<Switch checked={false} onChange={onChange} label="Powiadomienia" description="Opis" />);
    click(q("[role=switch]"));
    expect(onChange).toHaveBeenCalledWith(true);
    expect(q("[role=switch]").getAttribute("aria-describedby")).toBeTruthy();
  });

  it("pokazuje zapisywanie, gdy zmiana zwraca obietnicę, i blokuje kolejne kliknięcia", async () => {
    let resolve: () => void = () => undefined;
    const onChange = vi.fn(
      () =>
        new Promise<void>((done) => {
          resolve = done;
        }),
    );
    mount(<Switch checked onChange={onChange} label="Tryb" />);
    click(q("[role=switch]"));
    expect(q("[role=switch]").getAttribute("aria-busy")).toBe("true");
    click(q("[role=switch]"));
    expect(onChange).toHaveBeenCalledTimes(1);
    const { act } = await import("react");
    await act(async () => {
      resolve();
      await Promise.resolve();
    });
    expect(q("[role=switch]").getAttribute("aria-busy")).toBeNull();
  });

  it("wyłączony nie reaguje", () => {
    const onChange = vi.fn();
    mount(<Switch checked={false} onChange={onChange} label="X" disabled />);
    click(q("[role=switch]"));
    expect(onChange).not.toHaveBeenCalled();
  });
});

describe("Select", () => {
  const options = [
    { value: "pl", label: "Polski", description: "Język domyślny", icon: <i /> },
    { value: "en", label: "English", disabled: true },
    { value: "de", label: "Deutsch" },
  ] as const;

  function Pick({
    initial = null as "pl" | "en" | "de" | null,
    ...props
  }: Record<string, unknown> & { initial?: "pl" | "en" | "de" | null }) {
    const [value, setValue] = useState(initial);
    return <Select label="Język" value={value} onChange={setValue} options={options} {...props} />;
  }

  it("pokazuje tekst zastępczy, otwiera listę i wybiera pozycję myszą", () => {
    mount(<Pick />);
    expect(q(".nx-select__value").textContent).toBe("Wybierz");
    click(q("[role=combobox]"));
    expect(qa("[role=option]")).toHaveLength(3);
    expect(q("[role=combobox]").getAttribute("aria-expanded")).toBe("true");
    click(qa("[role=option]")[2] as Element);
    expect(q(".nx-select__value").textContent).toBe("Deutsch");
    expect(qa("[role=option]")).toHaveLength(0);
  });

  it("nie wybiera pozycji wyłączonej", () => {
    mount(<Pick initial="pl" />);
    click(q("[role=combobox]"));
    click(qa("[role=option]")[1] as Element);
    expect(qa("[role=option]")).toHaveLength(3);
    expect(q(".nx-select__check")).toBeTruthy();
  });

  it("obsługuje klawiaturę: otwarcie, strzałki z pominięciem wyłączonych, litera, Enter i Esc", () => {
    mount(<Pick initial="pl" />);
    const trigger = q("[role=combobox]");
    key(trigger, "ArrowDown");
    expect(trigger.getAttribute("aria-expanded")).toBe("true");
    key(trigger, "ArrowDown");
    expect(trigger.getAttribute("aria-activedescendant")).toMatch(/option-2$/);
    key(trigger, "ArrowUp");
    expect(trigger.getAttribute("aria-activedescendant")).toMatch(/option-0$/);
    key(trigger, "d");
    expect(trigger.getAttribute("aria-activedescendant")).toMatch(/option-2$/);
    key(trigger, "Enter");
    expect(q(".nx-select__value").textContent).toBe("Deutsch");
    key(trigger, " ");
    key(trigger, "Escape");
    expect(qa("[role=listbox]")).toHaveLength(0);
    key(trigger, "x");
    expect(qa("[role=listbox]")).toHaveLength(0);
  });

  it("zamyka listę po kliknięciu poza kontrolką i nie otwiera się wyłączona", () => {
    mount(<Pick error="Wybierz język" description="Opis" />);
    click(q("[role=combobox]"));
    fire(document.body, new MouseEvent("mousedown", { bubbles: true }));
    expect(qa("[role=listbox]")).toHaveLength(0);
    mount(<Pick disabled />);
    key(qa("[role=combobox]")[1] as Element, "Enter");
    expect(qa("[role=listbox]")).toHaveLength(0);
  });

  it("otwiera listę nad polem, gdy pod nim brakuje miejsca", () => {
    mount(<Pick />);
    const trigger = q("[role=combobox]");
    trigger.getBoundingClientRect = () => ({
      top: 700,
      bottom: 740,
      left: 0,
      right: 100,
      width: 100,
      height: 40,
      x: 0,
      y: 700,
      toJSON: () => ({}),
    });
    Object.defineProperty(window, "innerHeight", { value: 768, configurable: true });
    click(trigger);
    expect(q("[role=listbox]").getAttribute("data-placement")).toBe("top");
    expect(
      q("[role=listbox]", HTMLElement).style.getPropertyValue("--nx-select-max-height"),
    ).toMatch(/px$/);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
