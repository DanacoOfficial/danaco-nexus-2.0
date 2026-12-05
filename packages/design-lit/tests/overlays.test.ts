// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/overlays.test.ts
// Responsibility:   Implements overlays.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { describe, expect, it } from "vitest";
import "../src/index.ts";
import type {
  CommandItem,
  DialogConfirmDetail,
  NxCommandPalette,
  NxDialog,
  NxMenu,
  NxSheet,
} from "../src/index.ts";
import { click, input, key, listen, mount, q, settle } from "./support/dom.ts";

function dialogOf(element: Element, selector = "dialog"): HTMLDialogElement {
  return q(element, selector, HTMLDialogElement);
}

describe("nx-dialog", () => {
  async function dialog(attributes = "", body = ""): Promise<NxDialog> {
    return (await mount(
      `<nx-dialog heading="Usunąć plik?" description="Tej operacji nie cofniesz." ${attributes}>${body}</nx-dialog>`,
    )) as NxDialog;
  }

  it("otwiera natywne okno modalne, wiąże tytuł i opis i ustawia rolę alertdialog", async () => {
    const element = await dialog("open confirmable");
    const native = dialogOf(element);
    expect(native.open).toBe(true);
    expect(native.getAttribute("role")).toBe("alertdialog");
    expect(native.getAttribute("aria-labelledby")).toBe(q(element, "h2").id);
    expect(native.getAttribute("aria-describedby")).toBe(q(element, ".nx-dialog__description").id);
    expect(element.querySelector("[data-autofocus]")?.textContent).toContain("Potwierdź");
  });

  it("zamyka okno i przywraca fokus po zmianie open", async () => {
    const trigger = document.createElement("button");
    document.body.append(trigger);
    trigger.focus();
    const element = await dialog();
    element.open = true;
    await settle(element);
    expect(dialogOf(element).open).toBe(true);
    element.open = false;
    await settle(element);
    expect(dialogOf(element).open).toBe(false);
    expect(document.activeElement).toBe(trigger);
  });

  it("zgłasza zamknięcie przyciskiem, klawiszem Esc i kliknięciem w zasłonę", async () => {
    const element = await dialog("open");
    const changes = listen<boolean>(element, "nx-open-change");
    click(q(element, ".nx-dialog__header nx-icon-button button"));
    expect(changes.details).toEqual([false]);
    expect(element.open).toBe(false);
    element.open = true;
    await settle(element);
    dialogOf(element).dispatchEvent(new Event("cancel", { cancelable: true }));
    expect(changes.details).toHaveLength(2);
    element.open = true;
    await settle(element);
    click(dialogOf(element));
    expect(changes.details).toHaveLength(3);
  });

  it("nie zamyka formularza z niezapisanymi zmianami kliknięciem w zasłonę i można anulować zamknięcie", async () => {
    const element = await dialog("open variant=form dirty");
    const changes = listen(element, "nx-open-change");
    click(dialogOf(element));
    expect(changes.events).toHaveLength(0);
    const other = await dialog("open");
    other.addEventListener("nx-open-change", (event) => {
      event.preventDefault();
    });
    click(dialogOf(other));
    expect(other.open).toBe(true);
  });

  it("wymusza frazę potwierdzenia i opisuje powód zablokowania", async () => {
    const element = await dialog(
      'open confirmable variant="destructive" confirm-phrase="usuń" confirm-label="Usuń" cancel-label="Nie"',
    );
    const buttons = element.querySelectorAll(".nx-dialog__actions nx-button");
    expect(buttons[0]?.textContent.trim()).toBe("Nie");
    expect(buttons[1]?.getAttribute("disabled-reason")).toBe("Wpisz „usuń”, aby odblokować.");
    expect(dialogOf(element).getAttribute("role")).toBe("alertdialog");
    const field = q(element, "nx-text-field input", HTMLInputElement);
    input(field, "USUŃ");
    await settle(element);
    expect(
      element.querySelectorAll(".nx-dialog__actions nx-button")[1]?.hasAttribute("disabled-reason"),
    ).toBe(false);
  });

  it("zgłasza potwierdzenie i pokazuje wysyłanie do rozstrzygnięcia obietnicy", async () => {
    const element = await dialog("open confirmable");
    let finish: () => void = () => undefined;
    element.addEventListener("nx-confirm", (event) => {
      (event as CustomEvent<DialogConfirmDetail>).detail.waitUntil(
        new Promise<void>((resolve) => {
          finish = resolve;
        }),
      );
    });
    const confirm = q(element, ".nx-dialog__actions nx-button:last-child button");
    click(confirm);
    await settle(element);
    expect(
      q(element, ".nx-dialog__actions nx-button:last-child button").getAttribute("aria-busy"),
    ).toBe("true");
    finish();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await settle(element);
    expect(
      q(element, ".nx-dialog__actions nx-button:last-child button").hasAttribute("aria-busy"),
    ).toBe(false);
    click(q(element, ".nx-dialog__actions nx-button:last-child button"));
  });

  it("w wariancie form potwierdza Ctrl+Enter, o ile nie jest zablokowany", async () => {
    const element = await dialog('open confirmable variant="form" confirm-phrase="tak"');
    const confirms = listen(element, "nx-confirm");
    key(dialogOf(element), "Enter", { ctrlKey: true });
    expect(confirms.events).toHaveLength(0);
    element.confirmPhrase = "";
    element.footerHint = "Wskazówka";
    await settle(element);
    key(dialogOf(element), "Enter");
    expect(confirms.events).toHaveLength(0);
    key(dialogOf(element), "Enter", { metaKey: true });
    expect(confirms.events).toHaveLength(1);
    expect(q(element, ".nx-dialog__hint").textContent).toContain("Wskazówka");
  });

  it("pokazuje ikonę, treść i opis ze znacznika oraz używa atrybutu open bez showModal", async () => {
    const original = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, "showModal");
    Reflect.deleteProperty(HTMLDialogElement.prototype, "showModal");
    try {
      const element = (await mount(
        `<nx-dialog heading="Podgląd" open variant="preview"><span slot="description">Opis <b>złożony</b></span><p>Treść</p></nx-dialog>`,
      )) as NxDialog;
      element.icon = "image";
      await settle(element);
      expect(dialogOf(element).hasAttribute("open")).toBe(true);
      expect(q(element, ".nx-dialog__icon nx-icon")).toBeTruthy();
      expect(q(element, ".nx-dialog__description").textContent).toContain("złożony");
      expect(q(element, ".nx-dialog__body").textContent).toContain("Treść");
      expect(dialogOf(element).hasAttribute("role")).toBe(false);
    } finally {
      if (original) Object.defineProperty(HTMLDialogElement.prototype, "showModal", original);
    }
  });
});

describe("nx-sheet", () => {
  it("otwiera panel boczny, ustawia szerokość i stopkę z gniazda", async () => {
    const element = (await mount(
      `<nx-sheet heading="Filtry" open side="left" width="320px"><p>Treść</p><div slot="footer">Stopka</div></nx-sheet>`,
    )) as NxSheet;
    const native = dialogOf(element, "dialog.nx-sheet");
    expect(native.open).toBe(true);
    expect(native.dataset["side"]).toBe("left");
    expect(native.style.getPropertyValue("--nx-sheet-width")).toBe("320px");
    expect(q(element, ".nx-sheet__footer").textContent).toBe("Stopka");
    expect(q(element, ".nx-sheet__body").textContent).toContain("Treść");
  });

  it("zgłasza zamknięcie z przycisku, Esc i zasłony; bez stopki jej nie rysuje", async () => {
    const element = (await mount(`<nx-sheet heading="Panel" open></nx-sheet>`)) as NxSheet;
    expect(element.querySelector(".nx-sheet__footer")).toBeNull();
    const changes = listen<boolean>(element, "nx-open-change");
    click(q(element, ".nx-sheet__header nx-icon-button button"));
    element.open = true;
    await settle(element);
    dialogOf(element, "dialog.nx-sheet").dispatchEvent(new Event("cancel", { cancelable: true }));
    element.open = true;
    await settle(element);
    click(dialogOf(element, "dialog.nx-sheet"));
    expect(changes.details).toEqual([false, false, false]);
    element.open = true;
    await settle(element);
    element.addEventListener("nx-open-change", (event) => {
      event.preventDefault();
    });
    click(dialogOf(element, "dialog.nx-sheet"));
    expect(element.open).toBe(true);
    element.open = false;
    await settle(element);
    expect(dialogOf(element, "dialog.nx-sheet").open).toBe(false);
  });
});

describe("nx-menu", () => {
  const items = [
    { id: "open", label: "Otwórz", description: "w oknie", icon: "file", shortcut: ["⏎"] },
    { type: "separator" as const },
    { id: "view", label: "Widok", checked: true },
    { id: "plain", label: "Zwykły", checked: false },
    { id: "gone", label: "Niedostępny", disabled: true },
    {
      type: "group" as const,
      label: "Grupa",
      items: [{ id: "del", label: "Usuń", destructive: true }],
    },
  ];

  async function menu(): Promise<NxMenu> {
    const element = (await mount(
      `<nx-menu label="Akcje"><button slot="trigger">Menu</button></nx-menu>`,
    )) as NxMenu;
    element.items = items;
    await settle(element);
    return element;
  }

  it("otwiera menu przyciskiem, ustawia ARIA wyzwalacza i rysuje pozycje", async () => {
    const element = await menu();
    const trigger = q(element, "button");
    click(trigger);
    await settle(element);
    await Promise.resolve();
    expect(trigger.getAttribute("aria-expanded")).toBe("true");
    expect(trigger.getAttribute("aria-haspopup")).toBe("menu");
    expect(trigger.getAttribute("aria-controls")).toBe(q(element, "[role=menu]").id);
    expect(element.querySelectorAll("[role=menuitem], [role=menuitemradio]")).toHaveLength(5);
    expect(q(element, "[role=menuitemradio][aria-checked=true] .nx-menu__check")).toBeTruthy();
    expect(q(element, ".nx-menu__group-label").textContent).toBe("Grupa");
    expect(q(element, "[role=separator]")).toBeTruthy();
    expect(document.activeElement).toBe(q(element, "[data-row]"));
  });

  it("wybiera pozycję kliknięciem, wywołuje onSelect i zgłasza nx-select", async () => {
    const element = await menu();
    let called = 0;
    element.items = [{ id: "a", label: "A", onSelect: () => (called += 1) }];
    const selected = listen<string>(element, "nx-select");
    click(q(element, "button"));
    await settle(element);
    click(q(element, "[role=menuitem]"));
    await settle(element);
    expect(called).toBe(1);
    expect(selected.details).toEqual(["a"]);
    expect(element.querySelector("[role=menu]")).toBeNull();
    expect(document.activeElement).toBe(q(element, "button"));
  });

  it("obsługuje klawiaturę: strzałki, Home, End, litera, Enter, Esc i Tab", async () => {
    const element = await menu();
    const trigger = q(element, "button");
    click(trigger);
    await settle(element);
    const press = async (name: string) => {
      key(q(element, "[role=menu]"), name);
      await settle(element);
    };
    await press("ArrowDown");
    expect(q(element, "[data-active]").textContent).toContain("Widok");
    await press("End");
    expect(q(element, "[data-active]").textContent).toContain("Usuń");
    await press("Home");
    expect(q(element, "[data-active]").textContent).toContain("Otwórz");
    await press("ArrowUp");
    expect(q(element, "[data-active]").textContent).toContain("Usuń");
    await press("z");
    expect(q(element, "[data-active]").textContent).toContain("Zwykły");
    await press("q");
    expect(q(element, "[data-active]").textContent).toContain("Zwykły");
    const selected = listen<string>(element, "nx-select");
    await press("Enter");
    expect(selected.details).toEqual(["plain"]);
    click(trigger);
    await settle(element);
    await press("Escape");
    expect(element.querySelector("[role=menu]")).toBeNull();
    click(trigger);
    await settle(element);
    await press("Tab");
    expect(element.querySelector("[role=menu]")).toBeNull();
    key(trigger, "ArrowDown");
  });

  it("ignoruje wyłączoną pozycję i zamyka menu po kliknięciu poza nim", async () => {
    const element = await menu();
    click(q(element, "button"));
    await settle(element);
    const selected = listen(element, "nx-select");
    click(q(element, "[aria-disabled=true]"));
    q(element, ".nx-menu__item[data-destructive]").dispatchEvent(new MouseEvent("mouseenter"));
    expect(selected.events).toHaveLength(0);
    document.body.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
    await settle(element);
    expect(element.querySelector("[role=menu]")).toBeNull();
    element.remove();
  });

  it("czyta pozycje z elementów nx-menu-item i odświeża się po ich zmianie", async () => {
    const element = (await mount(
      `<nx-menu><button slot="trigger">Menu</button><nx-menu-item item-id="x" label="Pierwsza" icon="home" shortcut="Ctrl,1" description="opis" checkable checked></nx-menu-item><nx-menu-item label="Druga" destructive></nx-menu-item></nx-menu>`,
    )) as NxMenu;
    click(q(element, "button"));
    await settle(element);
    const rows = element.querySelectorAll("[role=menuitemradio], [role=menuitem]");
    expect(rows).toHaveLength(2);
    expect(rows[0]?.getAttribute("aria-checked")).toBe("true");
    const first = q(element, "nx-menu-item");
    first.setAttribute("label", "Zmieniona");
    await settle(element);
    expect(element.textContent).toContain("Zmieniona");
  });

  it("obsługuje wyzwalacz będący elementem zagnieżdżonym", async () => {
    const element = (await mount(
      `<nx-menu><nx-button slot="trigger">Menu</nx-button></nx-menu>`,
    )) as NxMenu;
    element.items = [{ id: "a", label: "A" }];
    await settle(element);
    click(q(element, "nx-button button"));
    await settle(element);
    await settle(element);
    expect(q(element, "nx-button button").getAttribute("aria-haspopup")).toBe("menu");
  });
});

describe("nx-command-palette", () => {
  const ran: unknown[] = [];
  const items: CommandItem[] = [
    {
      id: "f1",
      group: "files",
      label: "Raport",
      description: "PDF",
      icon: "file-pdf",
      meta: "wczoraj",
      shortcut: ["Ctrl", "R"],
      semanticMatch: true,
      sideBySide: true,
      preview: () => "Podgląd raportu",
      onRun: (options) => ran.push(options),
    },
    { id: "c1", group: "commands", label: "Ustawienia", onRun: (options) => ran.push(options) },
    { id: "t1", group: "tools", label: "Narzędzie" },
  ];

  async function palette(attributes = ""): Promise<NxCommandPalette> {
    const element = (await mount(
      `<nx-command-palette open ${attributes}></nx-command-palette>`,
    )) as NxCommandPalette;
    element.items = items;
    await settle(element);
    return element;
  }

  it("otwiera okno, grupuje wyniki i pokazuje podgląd wybranej pozycji", async () => {
    const element = await palette();
    expect(dialogOf(element).open).toBe(true);
    expect(element.querySelectorAll(".nx-command-palette__group-label")).toHaveLength(3);
    expect(q(element, "[role=option][aria-selected=true]").textContent).toContain("Raport");
    expect(q(element, ".nx-command-palette__preview").textContent).toContain("Podgląd raportu");
    expect(q(element, ".nx-command-palette__option-meta").textContent).toBe("wczoraj");
    expect(q(element, "nx-badge[tone=ai]")).toBeTruthy();
    expect(q(element, ".nx-command-palette__footer").textContent).toContain("otwórz obok");
    expect(document.activeElement).toBe(q(element, "input"));
  });

  it("porusza się strzałkami, uruchamia Enterem, a Shift+Enter otwiera obok", async () => {
    ran.length = 0;
    const element = await palette();
    const field = q(element, "input", HTMLInputElement);
    const runs = listen<{ id: string; sideBySide: boolean }>(element, "nx-run");
    key(field, "Enter", { shiftKey: true });
    expect(ran).toEqual([{ sideBySide: true }]);
    element.open = true;
    await settle(element);
    key(field, "ArrowDown");
    await settle(element);
    expect(q(element, "[aria-selected=true]").textContent).toContain("Ustawienia");
    key(field, "ArrowUp");
    key(field, "ArrowUp");
    await settle(element);
    expect(q(element, "[aria-selected=true]").textContent).toContain("Narzędzie");
    key(field, "ArrowDown");
    key(field, "Enter");
    expect(ran).toHaveLength(2);
    expect(runs.details[0]).toEqual({ id: "f1", sideBySide: true });
  });

  it("uruchamia pozycję kliknięciem, także Ctrl+kliknięciem obok", async () => {
    ran.length = 0;
    const element = await palette();
    const options = element.querySelectorAll("[role=option]");
    (options[1] as HTMLElement).dispatchEvent(new MouseEvent("mouseenter"));
    click(options[1] as HTMLElement);
    element.open = true;
    await settle(element);
    click(q(element, "[role=option]"), { ctrlKey: true });
    expect(ran).toEqual([{}, { sideBySide: true }]);
  });

  it("zmienia tryb przedrostkiem, Tabem i Backspace oraz przekazuje zapytanie", async () => {
    const element = await palette();
    const field = q(element, "input", HTMLInputElement);
    const modes = listen<string>(element, "nx-mode-change");
    const queries = listen<string>(element, "nx-query-change");
    input(field, ">ust");
    await settle(element);
    expect(element.mode).toBe("commands");
    expect(element.query).toBe("ust");
    expect(modes.details).toEqual(["commands"]);
    expect(q(element, "nx-badge[tone=accent]").textContent).toBe("Polecenia");
    input(field, "ustaw");
    expect(queries.details.at(-1)).toBe("ustaw");
    key(field, "Tab");
    expect(element.mode).toBe("files");
    element.query = "";
    await settle(element);
    key(field, "Backspace");
    expect(element.mode).toBe("all");
    input(field, "#nic");
    await settle(element);
    expect(element.mode).toBe("projects");
    input(field, "#drugi");
    expect(element.mode).toBe("projects");
    expect(element.query).toBe("#drugi");
  });

  it("pokazuje pusty stan z działaniem asystenta i obsługuje Ctrl+Enter", async () => {
    const element = await palette();
    element.items = [];
    element.query = "xyz";
    await settle(element);
    const asked = listen<string>(element, "nx-ask-assistant");
    expect(q(element, "nx-empty-state").getAttribute("heading")).toBe("Nic nie pasuje do „xyz”");
    click(q(element, "nx-empty-state nx-button button"));
    expect(asked.details).toEqual(["xyz"]);
    key(q(element, "input"), "Enter", { ctrlKey: true });
    expect(asked.details).toHaveLength(2);
    expect(element.open).toBe(false);
    element.query = "";
    element.open = true;
    await settle(element);
    expect(q(element, "nx-empty-state").getAttribute("heading")).toBe("Zacznij pisać");
    key(q(element, "input"), "ArrowDown");
    key(q(element, "input"), "Enter");
  });

  it("przełącza wyszukiwanie po znaczeniu, pokazuje ładowanie i zamyka się przez zasłonę i Esc", async () => {
    const element = await palette("semantic-toggle loading");
    expect(q(element, ".nx-command-palette__search-icon .nx-spinner")).toBeTruthy();
    const toggle = q(element, "button[role=switch]");
    const changes = listen<boolean>(element, "nx-semantic-change");
    click(toggle);
    await settle(element);
    expect(changes.details).toEqual([true]);
    expect(q(element, "button[role=switch]").getAttribute("aria-checked")).toBe("true");
    const closes = listen<boolean>(element, "nx-open-change");
    dialogOf(element).dispatchEvent(new Event("cancel", { cancelable: true }));
    element.open = true;
    await settle(element);
    click(dialogOf(element));
    expect(closes.details).toEqual([false, false]);
    element.showPreview = false;
    element.open = true;
    await settle(element);
    expect(element.querySelector(".nx-command-palette__preview")).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
