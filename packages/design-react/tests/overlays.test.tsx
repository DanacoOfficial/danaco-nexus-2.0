// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/overlays.test.tsx
// Responsibility:   Implements overlays.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { useState } from "react";
import { act } from "react";
import { describe, expect, it, vi } from "vitest";
import {
  Button,
  CommandPalette,
  Dialog,
  IconButton,
  Menu,
  Sheet,
  useCommandPaletteShortcut,
  type CommandItem,
  type CommandMode,
  type MenuEntry,
} from "../src/index.ts";
import { click, fire, key, mount, q, qa, typeInto } from "./support/dom.tsx";

describe("Dialog", () => {
  it("otwiera się jako modalny, ustawia role i zamyka przyciskiem oraz zdarzeniem cancel", () => {
    const onOpenChange = vi.fn();
    const m = mount(
      <Dialog
        open
        onOpenChange={onOpenChange}
        title="Usuń plik"
        description="Tej operacji nie cofniesz."
        icon={<i />}
      >
        treść
      </Dialog>,
    );
    const dialog = q("dialog", HTMLDialogElement);
    expect(dialog.open).toBe(true);
    expect(dialog.getAttribute("role")).toBe("alertdialog");
    expect(dialog.getAttribute("aria-describedby")).toBeTruthy();
    expect(q("h2").textContent).toBe("Usuń plik");
    click(q("button[aria-label='Zamknij']"));
    expect(onOpenChange).toHaveBeenCalledWith(false);
    const cancel = new Event("cancel", { cancelable: true });
    fire(dialog, cancel);
    expect(cancel.defaultPrevented).toBe(true);
    m.rerender(
      <Dialog open={false} onOpenChange={onOpenChange} title="Usuń plik">
        treść
      </Dialog>,
    );
    expect(q("dialog", HTMLDialogElement).open).toBe(false);
  });

  it("zamyka się kliknięciem w zasłonę tylko dla wariantów potwierdzenia i podglądu bez zmian", () => {
    const onOpenChange = vi.fn();
    mount(
      <>
        <Dialog open onOpenChange={onOpenChange} title="A" data-testid="a" />
        <Dialog open onOpenChange={onOpenChange} title="B" variant="form" data-testid="b" />
        <Dialog
          open
          onOpenChange={onOpenChange}
          title="C"
          variant="preview"
          dirty
          data-testid="c"
        />
      </>,
    );
    click(q("[data-testid=b]"));
    click(q("[data-testid=c]"));
    expect(onOpenChange).not.toHaveBeenCalled();
    click(q("[data-testid=a]"));
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("wymusza frazę potwierdzenia, pokazuje powód blokady i odblokowuje po wpisaniu", () => {
    const onConfirm = vi.fn();
    mount(
      <Dialog
        open
        onOpenChange={() => undefined}
        title="Usuń konto"
        variant="destructive"
        confirmPhrase="usuń"
        confirmLabel="Usuń konto"
        onConfirm={onConfirm}
        footerHint="Nieodwracalne"
      />,
    );
    const confirm = qa(".nx-dialog__actions button", HTMLButtonElement)[1] as HTMLButtonElement;
    expect(confirm.getAttribute("aria-disabled")).toBe("true");
    click(confirm);
    expect(onConfirm).not.toHaveBeenCalled();
    typeInto(q("input", HTMLInputElement), " USUŃ ");
    click(qa(".nx-dialog__actions button", HTMLButtonElement)[1] as HTMLButtonElement);
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(q(".nx-dialog__hint").textContent).toBe("Nieodwracalne");
  });

  it("pokazuje ładowanie na potwierdzeniu, gdy zwraca obietnicę", async () => {
    let resolve: () => void = () => undefined;
    const onConfirm = () =>
      new Promise<void>((done) => {
        resolve = done;
      });
    mount(<Dialog open onOpenChange={() => undefined} title="Zapisz" onConfirm={onConfirm} />);
    click(qa(".nx-dialog__actions button")[1] as Element);
    expect((qa(".nx-dialog__actions button")[1] as Element).getAttribute("aria-busy")).toBe("true");
    await act(async () => {
      resolve();
      await Promise.resolve();
    });
    expect((qa(".nx-dialog__actions button")[1] as Element).getAttribute("aria-busy")).toBeNull();
  });

  it("w formularzu Ctrl+Enter potwierdza, chyba że fraza blokuje", () => {
    const onConfirm = vi.fn();
    mount(
      <Dialog
        open
        onOpenChange={() => undefined}
        title="Formularz"
        variant="form"
        onConfirm={onConfirm}
      />,
    );
    const dialog = q("dialog");
    key(dialog, "Enter");
    expect(onConfirm).not.toHaveBeenCalled();
    key(dialog, "Enter", { ctrlKey: true });
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("oddaje fokus wyzwalaczowi po zamknięciu", () => {
    function Host() {
      const [open, setOpen] = useState(false);
      return (
        <>
          <Button
            onClick={() => {
              setOpen(true);
            }}
          >
            Otwórz
          </Button>
          <Dialog open={open} onOpenChange={setOpen} title="Okno" />
        </>
      );
    }
    mount(<Host />);
    const trigger = q("button");
    trigger.focus();
    click(trigger);
    expect(q("dialog", HTMLDialogElement).open).toBe(true);
    click(q("button[aria-label='Zamknij']"));
    expect(q("dialog", HTMLDialogElement).open).toBe(false);
    expect(document.activeElement).toBe(trigger);
  });

  it("używa atrybutu open, gdy przeglądarka nie zna showModal", () => {
    const original = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, "showModal");
    Reflect.deleteProperty(HTMLDialogElement.prototype, "showModal");
    mount(<Dialog open onOpenChange={() => undefined} title="Stare" />);
    expect(q("dialog").hasAttribute("open")).toBe(true);
    if (original) Object.defineProperty(HTMLDialogElement.prototype, "showModal", original);
  });
});

describe("Sheet", () => {
  it("otwiera panel z danej strony, ustawia szerokość i zamyka przyciskiem oraz zasłoną", () => {
    const onOpenChange = vi.fn();
    mount(
      <Sheet
        open
        onOpenChange={onOpenChange}
        title="Szczegóły"
        side="left"
        width="var(--nx-layout-panel-wide)"
        footer={<span>stopka</span>}
      >
        treść
      </Sheet>,
    );
    const sheet = q("dialog", HTMLDialogElement);
    expect(sheet.open).toBe(true);
    expect(sheet.dataset["side"]).toBe("left");
    expect(sheet.style.getPropertyValue("--nx-sheet-width")).toBe("var(--nx-layout-panel-wide)");
    expect(q(".nx-sheet__footer").textContent).toBe("stopka");
    click(q("button[aria-label='Zamknij panel']"));
    click(sheet);
    fire(sheet, new Event("cancel", { cancelable: true }));
    expect(onOpenChange).toHaveBeenCalledTimes(3);
  });

  it("bez stopki i szerokości używa wartości domyślnych", () => {
    mount(
      <Sheet open={false} onOpenChange={() => undefined} title="Panel">
        x
      </Sheet>,
    );
    expect(qa(".nx-sheet__footer")).toHaveLength(0);
    expect(q("dialog", HTMLDialogElement).open).toBe(false);
  });
});

describe("Menu", () => {
  const onSelect = vi.fn();
  const items: MenuEntry[] = [
    {
      id: "edit",
      label: "Edytuj",
      shortcut: ["E"],
      icon: <i />,
      description: "Zmień treść",
      onSelect,
    },
    { id: "off", label: "Wyłączone", disabled: true },
    { type: "separator" },
    {
      type: "group",
      label: "Widok",
      items: [
        { id: "list", label: "Lista", checked: true },
        { id: "grid", label: "Siatka", checked: false },
      ],
    },
    { id: "del", label: "Usuń", destructive: true, onSelect },
  ];

  function open() {
    mount(
      <Menu
        trigger={<IconButton icon={<i />} label="Więcej" />}
        items={items}
        align="end"
        side="top"
        label="Działania"
      />,
    );
    const trigger = q("button");
    click(trigger);
    return trigger;
  }

  it("otwiera się po kliknięciu, ma role ARIA i fokus na pierwszej dostępnej pozycji", () => {
    onSelect.mockClear();
    const trigger = open();
    expect(trigger.getAttribute("aria-expanded")).toBe("true");
    expect(q("[role=menu]").getAttribute("aria-label")).toBe("Działania");
    expect(qa("[role=menuitem]")).toHaveLength(3);
    expect(qa("[role=menuitemradio]")).toHaveLength(2);
    expect(document.activeElement?.textContent).toContain("Edytuj");
    expect(q("[role=separator]")).toBeTruthy();
  });

  it("obsługuje strzałki, Home, End, literę, Enter, Spację, Esc i Tab", () => {
    onSelect.mockClear();
    const trigger = open();
    const menu = q("[role=menu]");
    key(menu, "ArrowDown");
    expect(document.activeElement?.textContent).toBe("Lista");
    key(menu, "End");
    expect(document.activeElement?.textContent).toBe("Usuń");
    key(menu, "ArrowDown");
    expect(document.activeElement?.textContent).toContain("Edytuj");
    key(menu, "ArrowUp");
    expect(document.activeElement?.textContent).toBe("Usuń");
    key(menu, "Home");
    key(menu, "s");
    expect(document.activeElement?.textContent).toBe("Siatka");
    key(menu, "q");
    key(menu, "Escape");
    expect(qa("[role=menu]")).toHaveLength(0);
    click(trigger);
    key(q("[role=menu]"), "Enter");
    expect(onSelect).toHaveBeenCalledTimes(1);
    click(trigger);
    key(q("[role=menu]"), " ");
    expect(onSelect).toHaveBeenCalledTimes(2);
    click(trigger);
    key(q("[role=menu]"), "Tab");
    expect(qa("[role=menu]")).toHaveLength(0);
  });

  it("ignoruje klawisze przy zamkniętym menu, zamyka po kliknięciu poza menu i uruchamia pozycję kliknięciem", () => {
    onSelect.mockClear();
    const trigger = open();
    fire(document.body, new MouseEvent("mousedown", { bubbles: true }));
    expect(qa("[role=menu]")).toHaveLength(0);
    key(trigger, "ArrowDown");
    click(trigger);
    const itemsDom = qa("[role=menuitem]", HTMLElement);
    fire(itemsDom[0] as Element, new MouseEvent("mouseover", { bubbles: true }));
    click(itemsDom[2] as Element);
    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(qa("[role=menu]")).toHaveLength(0);
  });

  it("przyjmuje wyzwalacz niebędący elementem", () => {
    mount(<Menu trigger="tekst" items={[{ id: "a", label: "A" }]} />);
    expect(q(".nx-menu").textContent).toBe("tekst");
  });
});

describe("CommandPalette", () => {
  const run = vi.fn();
  const items: CommandItem[] = [
    {
      id: "f1",
      group: "files",
      label: "Plan.md",
      description: "docs",
      meta: "wczoraj",
      icon: <i />,
      onRun: run,
      preview: () => <p>Podgląd</p>,
      sideBySide: true,
    },
    {
      id: "c1",
      group: "commands",
      label: "Nowa rozmowa",
      shortcut: ["Ctrl", "N"],
      semanticMatch: true,
      onRun: run,
    },
  ];

  function Host({
    initialItems = items,
    extra = {},
  }: {
    initialItems?: CommandItem[];
    extra?: Record<string, unknown>;
  }) {
    const [mode, setMode] = useState<CommandMode>("all");
    const [query, setQuery] = useState("");
    const [semantic, setSemantic] = useState(false);
    return (
      <CommandPalette
        open
        onOpenChange={onOpenChange}
        mode={mode}
        onModeChange={setMode}
        query={query}
        onQueryChange={setQuery}
        items={initialItems}
        semantic={semantic}
        onSemanticChange={setSemantic}
        onAskAssistant={onAsk}
        {...extra}
      />
    );
  }
  const onOpenChange = vi.fn();
  const onAsk = vi.fn();

  it("grupuje wyniki, zaznacza pierwszą pozycję i pokazuje podgląd", () => {
    run.mockClear();
    mount(<Host />);
    expect(qa(".nx-command-palette__group-label").map((e) => e.textContent)).toEqual([
      "Pliki",
      "Polecenia",
    ]);
    expect(qa("[role=option]")[0]?.getAttribute("aria-selected")).toBe("true");
    expect(q(".nx-command-palette__preview").textContent).toBe("Podgląd");
    expect(q(".nx-command-palette__footer").textContent).toContain("otwórz obok");
    expect(q("[role=combobox]").getAttribute("aria-activedescendant")).toMatch(/f1$/);
  });

  it("obsługuje strzałki, Enter, Shift+Enter i Ctrl+Enter", () => {
    run.mockClear();
    onOpenChange.mockClear();
    onAsk.mockClear();
    mount(<Host />);
    const input = q("input");
    key(input, "ArrowDown");
    expect(qa("[role=option]")[1]?.getAttribute("aria-selected")).toBe("true");
    key(input, "ArrowUp");
    key(input, "ArrowUp");
    expect(qa("[role=option]")[1]?.getAttribute("aria-selected")).toBe("true");
    key(input, "Enter");
    expect(run).toHaveBeenLastCalledWith({});
    key(input, "ArrowDown");
    key(input, "Enter", { shiftKey: true });
    expect(run).toHaveBeenLastCalledWith({ sideBySide: true });
    key(input, "Enter", { ctrlKey: true });
    expect(onAsk).toHaveBeenCalledWith("");
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("uruchamia pozycję kliknięciem, także Ctrl+kliknięciem w drugim panelu", () => {
    run.mockClear();
    mount(<Host />);
    const options = qa("[role=option]");
    fire(options[0] as Element, new MouseEvent("mouseover", { bubbles: true }));
    click(options[0] as Element, { ctrlKey: true });
    expect(run).toHaveBeenLastCalledWith({ sideBySide: true });
  });

  it("przełącza tryby przedrostkiem, Tab i Backspace oraz zmienia wyszukiwanie po znaczeniu", () => {
    mount(<Host />);
    const input = q("input", HTMLInputElement);
    typeInto(input, ">kom");
    expect(q(".nx-badge").textContent).toBe("Polecenia");
    expect(q("input", HTMLInputElement).value).toBe("kom");
    typeInto(q("input", HTMLInputElement), "");
    key(q("input"), "Backspace");
    expect(qa(".nx-command-palette__search .nx-badge")).toHaveLength(0);
    key(q("input"), "Tab");
    expect(q(".nx-command-palette__search .nx-badge").textContent).toBe("Polecenia");
    typeInto(q("input", HTMLInputElement), "abc");
    click(q("[role=switch]"));
    expect(q("[role=switch]").getAttribute("aria-checked")).toBe("true");
    typeInto(q("input", HTMLInputElement), "zwykły");
  });

  it("pokazuje pusty wynik z działaniem asystenta i ładowanie", () => {
    onAsk.mockClear();
    mount(
      <Host
        initialItems={[]}
        extra={{ loading: true, showPreview: false, emptyDescription: "Własny opis" }}
      />,
    );
    expect(q(".nx-empty-state__title").textContent).toBe("Zacznij pisać");
    expect(q(".nx-empty-state__description").textContent).toBe("Własny opis");
    expect(q(".nx-spinner")).toBeTruthy();
    click(q(".nx-empty-state__actions button"));
    expect(onAsk).toHaveBeenCalled();
  });

  it("zamyka się zasłoną i zdarzeniem cancel oraz fokusuje pole po otwarciu", () => {
    onOpenChange.mockClear();
    mount(<Host />);
    expect(document.activeElement).toBe(q("input"));
    click(q("dialog"));
    fire(q("dialog"), new Event("cancel", { cancelable: true }));
    expect(onOpenChange).toHaveBeenCalledTimes(2);
  });

  it("skrót Ctrl K otwiera paletę i nie reaguje na inne klawisze", () => {
    const onOpen = vi.fn();
    function Shortcut() {
      useCommandPaletteShortcut(onOpen);
      return null;
    }
    mount(<Shortcut />);
    const other = new KeyboardEvent("keydown", { key: "j", ctrlKey: true, cancelable: true });
    fire(window as unknown as Element, other);
    expect(onOpen).not.toHaveBeenCalled();
    const open = new KeyboardEvent("keydown", { key: "K", metaKey: true, cancelable: true });
    fire(window as unknown as Element, open);
    expect(onOpen).toHaveBeenCalledTimes(1);
    expect(open.defaultPrevented).toBe(true);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
