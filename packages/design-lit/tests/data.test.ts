// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/data.test.ts
// Responsibility:   Implements data.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import "../src/index.ts";
import type {
  NxBadge,
  NxEmptyState,
  NxProgress,
  NxTable,
  NxTabs,
  NxTag,
  NxToastRegion,
  TableColumn,
} from "../src/index.ts";
import { announce } from "../src/index.ts";
import { click, key, listen, mount, q, settle } from "./support/dom.ts";

afterEach(() => {
  vi.useRealTimers();
});

describe("nx-card", () => {
  it("rysuje blok z nagłówkiem, treścią i stopką z gniazd", async () => {
    const element = await mount(
      `<nx-card selected><h3 slot="header">Tytuł</h3><p>Treść</p><div slot="footer">Stopka</div></nx-card>`,
    );
    const inner = q(element, ".nx-card__inner");
    expect([...inner.children].map((child) => child.textContent)).toEqual([
      "Tytuł",
      "Treść",
      "Stopka",
    ]);
    expect(q(element, ".nx-card").tagName).toBe("DIV");
    expect(q(element, ".nx-card").dataset["selected"]).toBe("true");
  });

  it("z href jest odsyłaczem, a z pressable przyciskiem zgłaszającym nx-press", async () => {
    const link = await mount(`<nx-card href="/a" selected>A</nx-card>`);
    expect(q(link, "a.nx-card").getAttribute("href")).toBe("/a");
    expect(q(link, "a.nx-card").getAttribute("aria-current")).toBe("true");
    expect(q(link, "a.nx-card").classList.contains("nx-focusable")).toBe(true);
    link.focus();
    expect(document.activeElement).toBe(q(link, "a"));

    const button = await mount(`<nx-card pressable>B</nx-card>`);
    const presses = listen(button, "nx-press");
    click(q(button, "button.nx-card"));
    expect(presses.events).toHaveLength(1);
    expect(q(button, "button.nx-card").getAttribute("aria-pressed")).toBe("false");
  });

  it("pozwala wymusić interaktywność wyglądu", async () => {
    const element = await mount(`<nx-card>A</nx-card>`);
    expect(q(element, ".nx-card").hasAttribute("data-interactive")).toBe(false);
    (element as unknown as { interactive: boolean }).interactive = true;
    await settle(element);
    expect(q(element, ".nx-card").hasAttribute("data-interactive")).toBe(true);
  });
});

describe("nx-badge i nx-tag", () => {
  it("rysuje plakietkę z tonem, kropką, ikoną i ładowaniem", async () => {
    const element = (await mount(`<nx-badge tone="success" dot>Gotowe</nx-badge>`)) as NxBadge;
    expect(q(element, ".nx-badge").dataset["tone"]).toBe("success");
    expect(q(element, ".nx-badge__dot")).toBeTruthy();
    element.icon = "check";
    await settle(element);
    expect(element.querySelector(".nx-badge__dot")).toBeNull();
    expect(q(element, "nx-icon")).toBeTruthy();
    element.loading = true;
    await settle(element);
    expect(q(element, ".nx-spinner")).toBeTruthy();
  });

  it("licznik ucina do 99+", async () => {
    const element = (await mount(`<nx-badge count="5"></nx-badge>`)) as NxBadge;
    expect(q(element, ".nx-badge").textContent).toBe("5");
    element.count = 150;
    await settle(element);
    expect(q(element, ".nx-badge").textContent).toBe("99+");
    expect(q(element, ".nx-badge").hasAttribute("data-count")).toBe(true);
  });

  it("etykieta zgłasza kliknięcie, usunięcie przyciskiem i klawiszem Backspace", async () => {
    const element = (await mount(
      `<nx-tag label="Pilne" pressable active removable icon="pin"></nx-tag>`,
    )) as NxTag;
    const presses = listen(element, "nx-press");
    const removes = listen(element, "nx-remove");
    const button = q(element, ".nx-tag__button");
    expect(button.getAttribute("aria-pressed")).toBe("true");
    expect(q(element, ".nx-tag").dataset["active"]).toBe("true");
    click(button);
    key(button, "Backspace");
    key(button, "a");
    click(q(element, "nx-icon-button button"));
    expect(presses.events).toHaveLength(1);
    expect(removes.events).toHaveLength(2);
    expect(q(element, "nx-icon-button").getAttribute("label")).toBe("Usuń: Pilne");
  });

  it("etykieta bez usuwania nie reaguje na Backspace i może być wyłączona", async () => {
    const element = await mount(`<nx-tag label="A" disabled></nx-tag>`);
    const removes = listen(element, "nx-remove");
    key(q(element, "button"), "Backspace");
    expect(removes.events).toHaveLength(0);
    expect(q(element, "button", HTMLButtonElement).disabled).toBe(true);
    expect(q(element, "button").hasAttribute("aria-pressed")).toBe(false);
  });
});

describe("nx-avatar", () => {
  it("pokazuje inicjały z nazwy albo obraz", async () => {
    const element = await mount(`<nx-avatar name="Anna Maria Nowak" size="lg"></nx-avatar>`);
    expect(q(element, "[role=img]").textContent).toBe("AM");
    expect(q(element, "[role=img]").getAttribute("aria-label")).toBe("Anna Maria Nowak");
    const image = await mount(`<nx-avatar name="Jan" src="/jan.png"></nx-avatar>`);
    expect(q(image, "img").getAttribute("alt")).toBe("Jan");
  });
});

describe("wskaźniki", () => {
  it("nx-progress rysuje wartość 0–1 i stan nieokreślony", async () => {
    const element = (await mount(
      `<nx-progress value="0.42" label="Wysyłanie" tone="ai"></nx-progress>`,
    )) as NxProgress;
    const track = q(element, "[role=progressbar]");
    expect(track.getAttribute("aria-valuenow")).toBe("42");
    expect(q(element, ".nx-progress__bar").style.getPropertyValue("inline-size")).toBe("42%");
    expect(track.getAttribute("aria-label")).toBe("Wysyłanie");
    element.value = undefined;
    element.label = "";
    await settle(element);
    expect(q(element, ".nx-progress__bar").hasAttribute("data-indeterminate")).toBe(true);
    expect(q(element, "[role=progressbar]").getAttribute("aria-label")).toBe("Postęp");
    element.value = 3;
    element.valueText = "gotowe";
    await settle(element);
    expect(q(element, "[role=progressbar]").getAttribute("aria-valuenow")).toBe("100");
    expect(q(element, "[role=progressbar]").getAttribute("aria-valuetext")).toBe("gotowe");
  });

  it("nx-progress-ring rysuje obwód proporcjonalnie do wartości", async () => {
    const element = await mount(
      `<nx-progress-ring value="0.5" size="24" label="Zapis"></nx-progress-ring>`,
    );
    const ring = q(element, "svg");
    expect(ring.getAttribute("aria-valuenow")).toBe("50");
    expect(ring.getAttribute("viewBox")).toBe("0 0 24 24");
    const [part, total] = (
      q(element, ".nx-progress-ring__value").getAttribute("stroke-dasharray") ?? ""
    ).split(" ");
    expect(Number(part) / Number(total)).toBeCloseTo(0.5);
  });

  it("nx-spinner jest dekoracyjny albo ma nazwę", async () => {
    const plain = await mount(`<nx-spinner></nx-spinner>`);
    expect(q(plain, ".nx-spinner").getAttribute("aria-hidden")).toBe("true");
    const named = await mount(`<nx-spinner size="md" tone="ai" label="Ładowanie"></nx-spinner>`);
    expect(q(named, ".nx-spinner").getAttribute("role")).toBe("status");
    expect(q(named, ".nx-spinner").dataset["tone"]).toBe("ai");
  });

  it("nx-skeleton rysuje kształty i wiele wierszy tekstu", async () => {
    const circle = await mount(
      `<nx-skeleton shape="circle" width="40px" height="40px"></nx-skeleton>`,
    );
    expect(q(circle, ".nx-skeleton").dataset["shape"]).toBe("circle");
    expect(q(circle, ".nx-skeleton").style.getPropertyValue("block-size")).toBe("40px");
    const lines = await mount(`<nx-skeleton lines="3"></nx-skeleton>`);
    expect(lines.querySelectorAll(".nx-skeleton")).toHaveLength(3);
    expect(q(lines, ".nx-skeleton-lines").getAttribute("aria-hidden")).toBe("true");
    const custom = await mount(`<nx-skeleton lines="2" width="50%"></nx-skeleton>`);
    expect(q(custom, ".nx-skeleton", HTMLElement).style.getPropertyValue("inline-size")).toBe(
      "50%",
    );
  });
});

interface Row {
  id: string;
  name: string;
  size: number;
}

describe("nx-table", () => {
  const rows: Row[] = [
    { id: "1", name: "Alfa", size: 10 },
    { id: "2", name: "Beta", size: 20 },
  ];
  const columns: TableColumn<Row>[] = [
    { key: "name", label: "Nazwa", sortable: true, render: (row) => row.name },
    {
      key: "size",
      label: "Rozmiar",
      numeric: true,
      width: "120px",
      render: (row) => String(row.size),
    },
  ];

  async function table(): Promise<NxTable<Row>> {
    const element = (await mount(`<nx-table label="Pliki"></nx-table>`)) as NxTable<Row>;
    element.columns = columns;
    element.rows = rows;
    await settle(element);
    return element;
  }

  it("rysuje wiersze, kolumny liczbowe i kierunek sortowania", async () => {
    const element = await table();
    expect(element.querySelectorAll("tbody tr")).toHaveLength(2);
    expect(q(element, "table").getAttribute("aria-label")).toBe("Pliki");
    expect(q(element, "table").getAttribute("aria-rowcount")).toBe("2");
    expect(element.querySelectorAll("th")[1]?.hasAttribute("data-numeric")).toBe(true);
    expect(
      element.querySelectorAll<HTMLElement>("th")[1]?.style.getPropertyValue("inline-size"),
    ).toBe("120px");
    expect(element.querySelectorAll("th")[0]?.getAttribute("aria-sort")).toBe("none");
    expect(element.querySelectorAll("th")[1]?.hasAttribute("aria-sort")).toBe(false);
    element.sort = { key: "name", direction: "asc" };
    await settle(element);
    expect(element.querySelectorAll("th")[0]?.getAttribute("aria-sort")).toBe("ascending");
  });

  it("przełącza sortowanie i zgłasza nx-sort-change", async () => {
    const element = await table();
    const sorts = listen(element, "nx-sort-change");
    click(q(element, ".nx-table__sort"));
    await settle(element);
    click(q(element, ".nx-table__sort"));
    await settle(element);
    expect(sorts.details).toEqual([
      { key: "name", direction: "asc" },
      { key: "name", direction: "desc" },
    ]);
    expect(element.querySelector("th")?.getAttribute("aria-sort")).toBe("descending");
  });

  it("zaznacza wiersze i wszystkie naraz, w tym stan mieszany", async () => {
    const element = await table();
    element.selectedIds = [];
    await settle(element);
    const selections = listen<string[]>(element, "nx-selection-change");
    const boxes = () => element.querySelectorAll<HTMLElement>("button[role=checkbox]");
    click(boxes()[1] as HTMLElement);
    await settle(element);
    expect(selections.details.at(-1)).toEqual(["1"]);
    expect(boxes()[0]?.getAttribute("aria-checked")).toBe("mixed");
    click(boxes()[0] as HTMLElement);
    await settle(element);
    expect(selections.details.at(-1)).toEqual(["1", "2"]);
    expect(boxes()[0]?.getAttribute("aria-checked")).toBe("true");
    click(boxes()[0] as HTMLElement);
    await settle(element);
    expect(selections.details.at(-1)).toEqual([]);
    click(boxes()[2] as HTMLElement);
    await settle(element);
    click(boxes()[2] as HTMLElement);
    await settle(element);
    expect(selections.details.at(-1)).toEqual([]);
    expect(q(element, "tbody tr").getAttribute("aria-selected")).toBe("false");
  });

  it("otwiera wiersz Enterem i dwukrotnym kliknięciem; spacja zaznacza", async () => {
    const element = await table();
    element.openable = true;
    element.selectedIds = [];
    await settle(element);
    const opens = listen<Row>(element, "nx-open");
    const row = q(element, "tbody tr");
    expect(row.getAttribute("tabindex")).toBe("0");
    key(row, "Enter");
    row.dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
    expect(opens.details).toHaveLength(2);
    const selections = listen<string[]>(element, "nx-selection-change");
    key(row, " ");
    expect(selections.details).toEqual([["1"]]);
    key(q(row, "button"), " ");
    expect(selections.details).toHaveLength(1);
  });

  it("pokazuje szkielet przy wczytywaniu i pusty stan z gniazda", async () => {
    const element = await table();
    element.loading = true;
    await settle(element);
    expect(q(element, "table").getAttribute("aria-busy")).toBe("true");
    expect(element.querySelectorAll("nx-skeleton")).toHaveLength(8);
    element.selectedIds = [];
    await settle(element);
    expect(element.querySelectorAll("tbody tr:first-child td")).toHaveLength(3);

    const empty = (await mount(
      `<nx-table label="Puste"><p slot="empty">Brak plików</p></nx-table>`,
    )) as NxTable<Row>;
    expect(q(empty, ".nx-table-wrap").textContent).toContain("Brak plików");
    expect(empty.querySelector("table")).toBeNull();
  });
});

describe("nx-tabs", () => {
  async function tabs(extra = ""): Promise<NxTabs> {
    const element = (await mount(
      `<nx-tabs label="Widok" value="a" ${extra}><p>Treść</p><p slot="panel-b">Panel B</p></nx-tabs>`,
    )) as NxTabs;
    element.items = [
      { value: "a", label: "Pierwsza", count: 3 },
      { value: "b", label: "Druga", icon: "home" },
      { value: "c", label: "Trzecia", disabled: true },
    ];
    await settle(element);
    return element;
  }

  it("rysuje zakładki z rolami, licznikami i panelem", async () => {
    const element = await tabs();
    const buttons = element.querySelectorAll("[role=tab]");
    expect(buttons).toHaveLength(3);
    expect(buttons[0]?.getAttribute("aria-selected")).toBe("true");
    expect(buttons[0]?.getAttribute("tabindex")).toBe("0");
    expect(buttons[1]?.getAttribute("tabindex")).toBe("-1");
    expect(q(element, "nx-badge[tone=accent]").textContent).toBe("3");
    expect(q(element, "[role=tabpanel]").textContent).toContain("Treść");
    expect((buttons[2] as HTMLButtonElement).disabled).toBe(true);
  });

  it("w trybie automatycznym strzałki przenoszą fokus i aktywują zakładkę", async () => {
    const element = await tabs();
    const changes = listen<string>(element, "nx-change");
    key(element.querySelectorAll("[role=tab]")[0] as Element, "ArrowRight");
    await settle(element);
    expect(changes.details).toEqual(["b"]);
    expect(element.value).toBe("b");
    expect(q(element, "[role=tabpanel]").textContent).toContain("Panel B");
    key(element.querySelectorAll("[role=tab]")[1] as Element, "ArrowLeft");
    expect(changes.details).toEqual(["b", "a"]);
  });

  it("w trybie ręcznym aktywacja wymaga Enter albo spacji", async () => {
    const element = await tabs('activation="manual"');
    const changes = listen<string>(element, "nx-change");
    const second = element.querySelectorAll("[role=tab]")[1] as HTMLElement;
    key(element.querySelectorAll("[role=tab]")[0] as Element, "ArrowRight");
    expect(changes.events).toHaveLength(0);
    key(second, "Enter");
    key(second, " ");
    key(second, "x");
    expect(changes.details).toEqual(["b", "b"]);
    click(second);
    expect(changes.details).toHaveLength(3);
  });

  it("bez treści nie rysuje panelu", async () => {
    const element = (await mount(`<nx-tabs label="A" value="a"></nx-tabs>`)) as NxTabs;
    element.items = [{ value: "a", label: "A" }];
    await settle(element);
    expect(element.querySelector("[role=tabpanel]")).toBeNull();
  });
});

describe("nx-empty-state", () => {
  it("rysuje komunikat z ikoną wariantu i nagłówkiem o wskazanym poziomie", async () => {
    const element = (await mount(
      `<nx-empty-state variant="error" heading="Błąd" description="Spróbuj ponownie" heading-level="2"></nx-empty-state>`,
    )) as NxEmptyState;
    expect(q(element, "h2").textContent).toBe("Błąd");
    expect(q(element, ".nx-empty-state").getAttribute("role")).toBe("alert");
    expect(q(element, ".nx-empty-state__icon nx-icon").getAttribute("name")).toBe("status-error");
    element.headingLevel = 4;
    element.variant = "empty";
    await settle(element);
    expect(q(element, "h4")).toBeTruthy();
    element.headingLevel = 3;
    await settle(element);
    expect(q(element, "h3")).toBeTruthy();
    expect(element.querySelector(".nx-empty-state__actions")).toBeNull();
  });

  it("pokazuje działania i zgłasza nx-action z rodzajem", async () => {
    const element = (await mount(
      `<nx-empty-state heading="Pusto"></nx-empty-state>`,
    )) as NxEmptyState;
    let selected = 0;
    element.primaryAction = { label: "Dodaj", onSelect: () => (selected += 1) };
    element.secondaryAction = { label: "Importuj", icon: "upload" };
    element.aiAction = { label: "Zapytaj" };
    await settle(element);
    const actions = listen<string>(element, "nx-action");
    const buttons = element.querySelectorAll(".nx-empty-state__actions nx-button");
    expect(buttons[0]?.getAttribute("variant")).toBe("primary");
    expect(buttons[2]?.getAttribute("variant")).toBe("ai");
    for (const button of buttons) click(q(button, "button"));
    expect(actions.details).toEqual(["primary", "secondary", "ai"]);
    expect(selected).toBe(1);
  });
});

describe("nx-toast-region", () => {
  async function region(): Promise<NxToastRegion> {
    return (await mount(`<nx-toast-region max="2"></nx-toast-region>`)) as NxToastRegion;
  }

  it("pokazuje dymki z rolą zależną od wariantu i ogranicza ich liczbę", async () => {
    const element = await region();
    element.show({ variant: "error", title: "Błąd" });
    element.show({ variant: "success", title: "Zapisano", description: "Plik" });
    const id = element.show({
      variant: "progress",
      title: "Wysyłanie",
      progress: { value: 0.3, label: "30%" },
    });
    await settle(element);
    const toasts = element.querySelectorAll(".nx-toast");
    expect(toasts).toHaveLength(2);
    expect(toasts[0]?.getAttribute("role")).toBe("status");
    expect(toasts[1]?.querySelector(".nx-spinner")).toBeTruthy();
    expect(toasts[1]?.querySelector("nx-progress")).toBeTruthy();
    element.patch(id, { title: "Prawie" });
    await settle(element);
    expect(element.textContent).toContain("Prawie");
    expect(q(element, "[role=region]").getAttribute("aria-label")).toBe("Powiadomienia");
  });

  it("błąd zostaje do ręcznego zamknięcia, a pozostałe znikają po czasie z tokenu", async () => {
    vi.useFakeTimers();
    document.documentElement.style.setProperty("--nx-delay-toast", "2000ms");
    document.documentElement.style.setProperty("--nx-delay-toast-long", "4s");
    const element = await region();
    const dismissed = listen<string>(element, "nx-dismiss");
    element.show({ variant: "error", title: "E", id: "e" });
    element.show({ variant: "success", title: "S", id: "s" });
    await settle(element);
    vi.advanceTimersByTime(2100);
    await settle(element);
    expect(dismissed.details).toEqual(["s"]);
    expect(element.querySelectorAll(".nx-toast")).toHaveLength(1);
    expect(q(element, ".nx-toast").getAttribute("role")).toBe("alert");
    expect(q(element, ".nx-toast").getAttribute("aria-live")).toBe("assertive");
    document.documentElement.style.removeProperty("--nx-delay-toast");
    document.documentElement.style.removeProperty("--nx-delay-toast-long");
  });

  it("wskazanie kursorem i fokus wstrzymują odliczanie, wznowienie liczy od nowa", async () => {
    vi.useFakeTimers();
    const element = await region();
    element.show({ variant: "info", title: "I", durationMs: 1000 });
    await settle(element);
    const toast = q(element, ".nx-toast");
    toast.dispatchEvent(new Event("pointerenter"));
    await settle(element);
    vi.advanceTimersByTime(5000);
    expect(element.querySelectorAll(".nx-toast")).toHaveLength(1);
    toast.dispatchEvent(new Event("pointerleave"));
    await settle(element);
    vi.advanceTimersByTime(900);
    expect(element.querySelectorAll(".nx-toast")).toHaveLength(1);
    toast.dispatchEvent(new Event("focusin", { bubbles: true }));
    await settle(element);
    toast.dispatchEvent(new Event("focusout", { bubbles: true }));
    await settle(element);
    vi.advanceTimersByTime(1100);
    await settle(element);
    expect(element.querySelectorAll(".nx-toast")).toHaveLength(0);
  });

  it("zamyka dymek przyciskiem i Esc oraz uruchamia działania", async () => {
    const element = await region();
    let undone = 0;
    element.show({
      variant: "undo",
      title: "Usunięto",
      durationMs: null,
      actions: [{ label: "Cofnij", onSelect: () => (undone += 1) }],
    });
    element.show({ variant: "warning", title: "Uwaga", durationMs: null, id: "w" });
    await settle(element);
    click(q(element, ".nx-toast__actions nx-button button"));
    expect(undone).toBe(1);
    click(q(element, "nx-icon-button button"));
    await settle(element);
    expect(element.querySelectorAll(".nx-toast")).toHaveLength(1);
    key(q(element, ".nx-toast"), "Escape");
    await settle(element);
    expect(element.querySelectorAll(".nx-toast")).toHaveLength(0);
    element.remove();
  });

  it("ponowne pokazanie dymka o tym samym id zastępuje poprzedni", async () => {
    const element = await region();
    element.show({ variant: "info", title: "A", id: "x", durationMs: null });
    element.show({ variant: "info", title: "B", id: "x", durationMs: null });
    await settle(element);
    expect(element.querySelectorAll(".nx-toast")).toHaveLength(1);
    expect(element.textContent).toContain("B");
  });
});

describe("nx-announcer", () => {
  it("wpisuje komunikat do stałego obszaru status", async () => {
    const element = await mount(`<nx-announcer></nx-announcer>`);
    announce("Zapisano");
    await settle(element);
    expect(q(element, "[role=status]").textContent).toBe("Zapisano");
    announce("Zapisano");
    announce("");
    await settle(element);
    expect(q(element, "[role=status]").textContent).toBe("");
    element.remove();
    announce("Po odłączeniu");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
