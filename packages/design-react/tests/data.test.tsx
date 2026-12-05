// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/data.test.tsx
// Responsibility:   Implements data.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { act, useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  Announcer,
  Avatar,
  Badge,
  Card,
  EmptyState,
  ErrorBoundary,
  Table,
  Tabs,
  Tag,
  ToastProvider,
  ToastRegion,
  initialsOf,
  announce,
  useToast,
  type TableColumn,
  type TableSort,
  type ToastApi,
} from "../src/index.ts";
import { click, fire, focusIn, hover, key, mount, q, qa, unhover } from "./support/dom.tsx";

afterEach(() => {
  vi.useRealTimers();
  document.documentElement.removeAttribute("style");
});

describe("Card", () => {
  it("renderuje kartę statyczną, przycisk i odsyłacz z właściwym znacznikiem", () => {
    const onClick = vi.fn();
    mount(
      <>
        <Card header={<b>nagłówek</b>} footer={<i>stopka</i>}>
          treść
        </Card>
        <Card onClick={onClick} selected>
          przycisk
        </Card>
        <Card href="/x" selected>
          link
        </Card>
        <Card interactive={false} onClick={onClick}>
          bez uniesienia
        </Card>
      </>,
    );
    const cards = qa(".nx-card");
    expect(cards[0]?.tagName).toBe("DIV");
    expect(cards[0]?.hasAttribute("data-interactive")).toBe(false);
    expect(cards[1]?.tagName).toBe("BUTTON");
    expect(cards[1]?.getAttribute("aria-pressed")).toBe("true");
    expect(cards[2]?.tagName).toBe("A");
    expect(cards[2]?.getAttribute("aria-current")).toBe("true");
    expect(cards[3]?.hasAttribute("data-interactive")).toBe(false);
    click(cards[1] as Element);
    expect(onClick).toHaveBeenCalled();
  });
});

describe("Badge, Tag i Avatar", () => {
  it("Badge pokazuje ton, kropkę, ładowanie i licznik z ograniczeniem do 99+", () => {
    mount(
      <>
        <Badge tone="success" dot>
          Aktywne
        </Badge>
        <Badge loading>Wczytuję</Badge>
        <Badge icon={<i />} dot>
          Z ikoną
        </Badge>
        <Badge count={7} />
        <Badge count={120} />
      </>,
    );
    const badges = qa(".nx-badge");
    expect(badges[0]?.getAttribute("data-tone")).toBe("success");
    expect(badges[0]?.querySelector(".nx-badge__dot")).toBeTruthy();
    expect(badges[1]?.querySelector(".nx-spinner")).toBeTruthy();
    expect(badges[2]?.querySelector(".nx-badge__dot")).toBeNull();
    expect(badges[3]?.textContent).toBe("7");
    expect(badges[4]?.textContent).toBe("99+");
  });

  it("Tag przełącza filtr i usuwa się przyciskiem albo Backspace", () => {
    const onClick = vi.fn();
    const onRemove = vi.fn();
    mount(<Tag label="Pilne" icon={<i />} active onClick={onClick} onRemove={onRemove} />);
    click(q(".nx-tag__button"));
    expect(onClick).toHaveBeenCalled();
    expect(q(".nx-tag__button").getAttribute("aria-pressed")).toBe("true");
    click(q("button[aria-label='Usuń: Pilne']"));
    key(q(".nx-tag__button"), "Backspace");
    key(q(".nx-tag__button"), "a");
    expect(onRemove).toHaveBeenCalledTimes(2);
  });

  it("Tag bez działań i wyłączony", () => {
    mount(<Tag label="Stały" disabled removeLabel="Zdejmij" onRemove={() => undefined} />);
    expect(q(".nx-tag__button").hasAttribute("disabled")).toBe(true);
    expect(q("button[aria-label='Zdejmij']")).toBeTruthy();
    expect(q(".nx-tag__button").getAttribute("aria-pressed")).toBeNull();
  });

  it("Avatar pokazuje obraz albo inicjały z polskimi znakami", () => {
    expect(initialsOf("  łukasz  żółć kowalski ")).toBe("ŁŻ");
    expect(initialsOf("")).toBe("");
    mount(
      <>
        <Avatar name="Anna Nowak" />
        <Avatar name="Jan" src="/a.png" size="lg" />
      </>,
    );
    expect(q("[role=img]").getAttribute("aria-label")).toBe("Anna Nowak");
    expect(q("[role=img]").textContent).toBe("AN");
    expect(q("img").getAttribute("alt")).toBe("Jan");
  });
});

interface Row {
  id: string;
  name: string;
  size: number;
}

const rows: Row[] = [
  { id: "a", name: "Alfa", size: 10 },
  { id: "b", name: "Beta", size: 20 },
];

const columns: TableColumn<Row>[] = [
  { key: "name", label: "Nazwa", sortable: true, width: "50%", render: (row) => row.name },
  { key: "size", label: "Rozmiar", numeric: true, render: (row) => row.size },
];

describe("Table", () => {
  function Host({ onOpen }: { onOpen?: (row: Row) => void }) {
    const [sort, setSort] = useState<TableSort | undefined>(undefined);
    const [selected, setSelected] = useState<string[]>([]);
    return (
      <Table
        label="Pliki"
        columns={columns}
        rows={rows}
        rowId={(row) => row.id}
        {...(sort ? { sort } : {})}
        onSortChange={setSort}
        selectedIds={selected}
        onSelectionChange={setSelected}
        {...(onOpen ? { onOpen } : {})}
      />
    );
  }

  it("sortuje po kliknięciu nagłówka: rosnąco, malejąco i oznacza aria-sort", () => {
    mount(<Host />);
    const header = q("th[aria-sort]");
    expect(header.getAttribute("aria-sort")).toBe("none");
    click(q(".nx-table__sort"));
    expect(q("th[aria-sort]").getAttribute("aria-sort")).toBe("ascending");
    click(q(".nx-table__sort"));
    expect(q("th[aria-sort]").getAttribute("aria-sort")).toBe("descending");
  });

  it("zaznacza wiersze pojedynczo i wszystkie, ze stanem mieszanym", () => {
    mount(<Host />);
    const boxes = () => qa("[role=checkbox]");
    click(boxes()[1] as Element);
    expect(boxes()[0]?.getAttribute("aria-checked")).toBe("mixed");
    expect(qa("tbody tr")[0]?.getAttribute("aria-selected")).toBe("true");
    click(boxes()[0] as Element);
    expect(boxes()[0]?.getAttribute("aria-checked")).toBe("true");
    click(boxes()[0] as Element);
    expect(boxes()[0]?.getAttribute("aria-checked")).toBe("false");
    click(boxes()[1] as Element);
    click(boxes()[1] as Element);
    expect(boxes()[1]?.getAttribute("aria-checked")).toBe("false");
  });

  it("otwiera wiersz Enterem i podwójnym kliknięciem, a Spacja zaznacza", () => {
    const onOpen = vi.fn();
    mount(<Host onOpen={onOpen} />);
    const row = qa("tbody tr")[0] as Element;
    key(row, "Enter");
    fire(row, new MouseEvent("dblclick", { bubbles: true }));
    expect(onOpen).toHaveBeenCalledTimes(2);
    key(row, " ");
    expect(row.getAttribute("aria-selected")).toBe("true");
    key(row, "x");
  });

  it("pokazuje szkielet przy wczytywaniu i pusty stan bez wierszy", () => {
    const m = mount(
      <Table
        label="Pliki"
        columns={columns}
        rows={[]}
        rowId={(row: Row) => row.id}
        loading
        selectedIds={[]}
        onSelectionChange={() => undefined}
      />,
    );
    expect(q("table").getAttribute("aria-busy")).toBe("true");
    expect(qa(".nx-skeleton")).toHaveLength(8);
    m.rerender(
      <Table
        label="Pliki"
        columns={columns}
        rows={[]}
        rowId={(row: Row) => row.id}
        empty={<p>Brak plików</p>}
      />,
    );
    expect(qa("table")).toHaveLength(0);
    expect(q(".nx-table-wrap").textContent).toBe("Brak plików");
  });

  it("tabela bez zaznaczania ani sortowania nie pokazuje kontrolek", () => {
    mount(
      <Table label="P" columns={columns} rows={rows} rowId={(row) => row.id} density="touch" />,
    );
    expect(qa("[role=checkbox]")).toHaveLength(0);
    click(q(".nx-table__sort"));
    expect(q("table").getAttribute("data-density")).toBe("touch");
  });
});

describe("Tabs", () => {
  const items = [
    { value: "a", label: "Pierwsza", count: 2 },
    { value: "b", label: "Druga", disabled: true },
    { value: "c", label: "Trzecia", icon: <i /> },
  ] as const;

  function Host({ activation }: { activation?: "manual" }) {
    const [value, setValue] = useState<"a" | "b" | "c">("a");
    return (
      <Tabs
        label="Widoki"
        items={items}
        value={value}
        onChange={setValue}
        {...(activation ? { activation } : {})}
      >
        <p>panel {value}</p>
      </Tabs>
    );
  }

  it("przechodzi strzałkami z pominięciem wyłączonych i aktywuje automatycznie", () => {
    mount(<Host />);
    const [first] = qa("[role=tab]");
    expect(first?.getAttribute("aria-selected")).toBe("true");
    key(first as Element, "ArrowRight");
    expect(qa("[role=tab]")[2]?.getAttribute("aria-selected")).toBe("true");
    expect(q("[role=tabpanel]").textContent).toBe("panel c");
    key(qa("[role=tab]")[2] as Element, "ArrowLeft");
    expect(qa("[role=tab]")[0]?.getAttribute("aria-selected")).toBe("true");
    expect(q(".nx-badge").textContent).toBe("2");
  });

  it("w trybie ręcznym aktywuje dopiero Enter lub Spacja", () => {
    mount(<Host activation="manual" />);
    key(qa("[role=tab]")[0] as Element, "ArrowRight");
    expect(q("[role=tabpanel]").textContent).toBe("panel a");
    key(qa("[role=tab]")[2] as Element, "Enter");
    expect(q("[role=tabpanel]").textContent).toBe("panel c");
    key(qa("[role=tab]")[2] as Element, "x");
    click(qa("[role=tab]")[0] as Element);
    expect(q("[role=tabpanel]").textContent).toBe("panel a");
  });
});

describe("EmptyState", () => {
  it("pokazuje ikonę wariantu, nagłówek wskazanego poziomu i działania", () => {
    const [a, b, c] = [vi.fn(), vi.fn(), vi.fn()];
    mount(
      <EmptyState
        variant="error"
        title="Błąd"
        description="Opis"
        headingLevel={2}
        primaryAction={{ label: "Ponów", onSelect: a }}
        secondaryAction={{ label: "Wróć", icon: <i />, onSelect: b }}
        aiAction={{ label: "Zapytaj", onSelect: c }}
      />,
    );
    expect(q("h2").textContent).toBe("Błąd");
    expect(q(".nx-empty-state").getAttribute("role")).toBe("alert");
    for (const button of qa(".nx-empty-state__actions button")) click(button);
    expect([a, b, c].map((fn) => fn.mock.calls.length)).toEqual([1, 1, 1]);
  });

  it("używa własnej ikony i pomija opis i działania", () => {
    mount(<EmptyState icon={<i data-own />} title="Pusto" variant="first-run" />);
    expect(q("[data-own]")).toBeTruthy();
    expect(qa(".nx-empty-state__actions")).toHaveLength(0);
    mount(<EmptyState title="Wyniki" variant="no-results" />);
    mount(
      <EmptyState
        title="Domyślny"
        aiAction={{ label: "Zapytaj", icon: <b />, onSelect: () => undefined }}
      />,
    );
  });
});

describe("ErrorBoundary", () => {
  function Bomb(): never {
    throw new Error("rysowanie");
  }

  it("zamienia błąd rysowania na pusty stan z możliwością ponowienia i zgłasza błąd", () => {
    const onError = vi.fn();
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    let fail = true;
    function Maybe() {
      if (fail) return <Bomb />;
      return <p>działa</p>;
    }
    mount(
      <ErrorBoundary onError={onError}>
        <Maybe />
      </ErrorBoundary>,
    );
    expect(q("h2").textContent).toBe("Coś się tu zacięło");
    expect(onError).toHaveBeenCalledTimes(1);
    fail = false;
    click(qa(".nx-empty-state__actions button")[0] as Element);
    expect(q("p").textContent).toBe("działa");
  });

  it("używa własnego widoku błędu", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    mount(
      <ErrorBoundary fallback={(error) => <p>własny: {error.message}</p>}>
        <Bomb />
      </ErrorBoundary>,
    );
    expect(q("p").textContent).toBe("własny: rysowanie");
  });

  it("odświeża stronę drugim przyciskiem", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    const reload = vi.fn();
    vi.stubGlobal("location", { reload });
    mount(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>,
    );
    click(qa(".nx-empty-state__actions button")[1] as Element);
    expect(reload).toHaveBeenCalled();
    vi.unstubAllGlobals();
  });
});

describe("powiadomienia", () => {
  let api: ToastApi | null = null;
  function Capture() {
    api = useToast();
    return null;
  }
  const toast = (): ToastApi => {
    if (!api) throw new Error("brak API");
    return api;
  };

  it("pokazuje dymek, zamyka go po czasie z tokenu i przyciskiem, a błąd zostaje do zamknięcia", () => {
    vi.useFakeTimers();
    document.documentElement.style.setProperty("--nx-delay-toast", "5000ms");
    mount(
      <ToastProvider max={2}>
        <Capture />
      </ToastProvider>,
    );
    expect(q("[role=region]").getAttribute("aria-label")).toBe("Powiadomienia");
    act(() => {
      toast().show({ variant: "success", title: "Zapisano" });
      toast().show({ id: "err", variant: "error", title: "Błąd", description: "Spróbuj ponownie" });
    });
    expect(qa(".nx-toast")).toHaveLength(2);
    expect(qa(".nx-toast")[1]?.getAttribute("role")).toBe("alert");
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(qa(".nx-toast")).toHaveLength(1);
    click(q("button[aria-label='Zamknij powiadomienie']"));
    expect(qa(".nx-toast")).toHaveLength(0);
  });

  it("ogranicza liczbę dymków, aktualizuje postęp i obsługuje akcje", () => {
    const onUndo = vi.fn();
    mount(
      <ToastProvider>
        <Capture />
      </ToastProvider>,
    );
    act(() => {
      toast().show({
        id: "p",
        variant: "progress",
        title: "Wysyłanie",
        progress: { value: 0.2, label: "20%" },
      });
      toast().show({
        variant: "undo",
        title: "Usunięto",
        actions: [{ label: "Cofnij", onSelect: onUndo }],
        durationMs: null,
      });
      toast().show({ variant: "info", title: "Info" });
      toast().show({ variant: "warning", title: "Uwaga" });
    });
    expect(qa(".nx-toast")).toHaveLength(3);
    expect(qa(".nx-toast")[0]?.textContent).toContain("Usunięto");
    act(() => {
      toast().update("p", { title: "x" });
      toast().dismiss("missing");
    });
    click(q(".nx-toast__actions button"));
    expect(onUndo).toHaveBeenCalled();
  });

  it("wstrzymuje odliczanie przy wskazaniu i fokusie, a Esc zamyka dymek", () => {
    vi.useFakeTimers();
    document.documentElement.style.setProperty("--nx-delay-toast", "1000ms");
    mount(
      <ToastProvider>
        <Capture />
      </ToastProvider>,
    );
    act(() => {
      toast().show({ variant: "success", title: "A" });
    });
    const item = q(".nx-toast");
    hover(item);
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(qa(".nx-toast")).toHaveLength(1);
    unhover(item);
    focusIn(item);
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(qa(".nx-toast")).toHaveLength(1);
    act(() => {
      item.dispatchEvent(new FocusEvent("focusout", { bubbles: true }));
    });
    key(item, "Escape");
    expect(qa(".nx-toast")).toHaveLength(0);
  });

  it("useToast poza dostawcą zgłasza czytelny błąd", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    expect(() => mount(<Capture />)).toThrow("useToast wymaga ToastProvider");
  });

  it("ToastRegion bez dostawcy renderuje przekazane dymki", () => {
    mount(
      <ToastRegion
        toasts={[{ id: "x", variant: "info", title: "Ręczny" }]}
        onDismiss={() => undefined}
      />,
    );
    expect(q(".nx-toast__title").textContent).toBe("Ręczny");
  });
});

describe("Announcer", () => {
  it("ogłasza komunikaty w stałym obszarze status i pomija powtórzenia", () => {
    mount(<Announcer />);
    const region = q("[role=status]");
    expect(region.getAttribute("aria-live")).toBe("polite");
    act(() => {
      announce("Zapisano zmiany");
      announce("Zapisano zmiany");
    });
    expect(region.textContent).toBe("Zapisano zmiany");
    act(() => {
      announce("");
    });
    expect(region.textContent).toBe("");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
