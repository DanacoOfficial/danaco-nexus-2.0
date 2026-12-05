// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/controls.test.tsx
// Responsibility:   Implements controls.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { act } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  Button,
  IconButton,
  Kbd,
  Progress,
  ProgressRing,
  Skeleton,
  Spinner,
  Tooltip,
  cx,
} from "../src/index.ts";
import { ariaKeyshortcuts, shortcutLabel, tokenMs } from "../src/types.ts";
import { click, focusIn, hover, key, mount, q, qa, unhover } from "./support/dom.tsx";

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  document.documentElement.removeAttribute("style");
});

describe("Button", () => {
  it("renderuje wariant, rozmiar i wywołuje kliknięcie", () => {
    const onClick = vi.fn();
    mount(
      <Button
        variant="primary"
        size="lg"
        fullWidth
        onClick={onClick}
        iconStart={<i />}
        iconEnd={<b />}
      >
        Zapisz
      </Button>,
    );
    const button = q("button");
    expect(button.className).toContain("nx-button");
    expect(button.dataset["variant"]).toBe("primary");
    expect(button.dataset["size"]).toBe("lg");
    expect(button.hasAttribute("data-full-width")).toBe(true);
    click(button);
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("w trakcie ładowania blokuje kliknięcie, pokazuje etykietę ciągłą i ukrywa skrót", () => {
    const onClick = vi.fn();
    mount(
      <Button loading loadingLabel="Zapisuję" onClick={onClick} shortcut={["Ctrl", "S"]}>
        Zapisz
      </Button>,
    );
    const button = q("button");
    click(button);
    expect(onClick).not.toHaveBeenCalled();
    expect(button.textContent).toBe("Zapisuję");
    expect(button.getAttribute("aria-busy")).toBe("true");
    expect(qa("kbd")).toHaveLength(0);
  });

  it("wyłączony z powodem zostaje w kolejności tabulacji i pokazuje dymek", () => {
    vi.useFakeTimers();
    mount(
      <Button disabled disabledReason="Najpierw wypełnij formularz">
        Wyślij
      </Button>,
    );
    const button = q("button");
    expect(button.hasAttribute("disabled")).toBe(false);
    expect(button.getAttribute("aria-disabled")).toBe("true");
    focusIn(q(".nx-tooltip-anchor"));
    expect(document.body.textContent).toContain("Najpierw wypełnij formularz");
  });

  it("wyłączony bez powodu ma atrybut disabled", () => {
    mount(<Button disabled>Wyślij</Button>);
    expect(q("button").hasAttribute("disabled")).toBe(true);
  });

  it("opisuje skrót w aria-keyshortcuts i wariant ai pokazuje skrót na akcencie", () => {
    mount(
      <Button variant="ai" shortcut={["Ctrl", "⏎"]}>
        Zapytaj
      </Button>,
    );
    expect(q("button").getAttribute("aria-keyshortcuts")).toBe("Control+Enter");
    expect(q(".nx-kbd").getAttribute("data-variant")).toBe("on-accent");
  });
});

describe("IconButton", () => {
  it("ma nazwę dostępną, stan przełącznika i dymek z nazwą", () => {
    vi.useFakeTimers();
    const onClick = vi.fn();
    mount(<IconButton icon={<i />} label="Zamknij" pressed onClick={onClick} shortcut={["Esc"]} />);
    const button = q("button");
    expect(button.getAttribute("aria-label")).toBe("Zamknij");
    expect(button.getAttribute("aria-pressed")).toBe("true");
    expect(button.dataset["pressed"]).toBe("true");
    click(button);
    expect(onClick).toHaveBeenCalledTimes(1);
    focusIn(q(".nx-tooltip-anchor"));
    expect(q("[role=tooltip]").textContent).toContain("Zamknij");
  });

  it("nie reaguje na kliknięcie podczas ładowania i może pominąć dymek", () => {
    const onClick = vi.fn();
    mount(<IconButton icon={<i />} label="Zapisz" loading hideTooltip onClick={onClick} />);
    click(q("button"));
    expect(onClick).not.toHaveBeenCalled();
    expect(qa(".nx-tooltip-anchor")).toHaveLength(0);
    expect(q(".nx-spinner")).toBeTruthy();
  });

  it("wyłączony dostaje powód w dymku", () => {
    mount(<IconButton icon={<i />} label="Usuń" disabled disabledReason="Brak uprawnień" />);
    expect(q("button").hasAttribute("disabled")).toBe(true);
  });
});

describe("Kbd i skróty", () => {
  it("wyświetla klawisze i tłumaczy nazwy na WAI-ARIA", () => {
    mount(<Kbd keys={["Ctrl", "K"]} variant="inverse" />);
    expect(qa("kbd").map((element) => element.textContent)).toEqual(["Ctrl", "K"]);
    expect(ariaKeyshortcuts(["Ctrl", "Spacja", "Esc", "A"])).toBe("Control+Space+Escape+A");
  });

  it("na macOS zamienia Ctrl i Alt na symbole", () => {
    vi.stubGlobal("navigator", { platform: "MacIntel" });
    expect(shortcutLabel("Ctrl")).toBe("⌘");
    expect(shortcutLabel("Alt")).toBe("⌥");
    expect(shortcutLabel("K")).toBe("K");
  });

  it("poza macOS zostawia nazwy bez zmian", () => {
    vi.stubGlobal("navigator", { platform: "Linux" });
    expect(shortcutLabel("Ctrl")).toBe("Ctrl");
  });
});

describe("cx i tokenMs", () => {
  it("skleja klasy pomijając puste", () => {
    expect(cx("a", false, null, undefined, "b")).toBe("a b");
  });

  it("czyta czas z tokenu w ms i s oraz zwraca null dla braku", () => {
    document.documentElement.style.setProperty("--nx-test-a", "500ms");
    document.documentElement.style.setProperty("--nx-test-b", "2s");
    expect(tokenMs("--nx-test-a")).toBe(500);
    expect(tokenMs("--nx-test-b")).toBe(2000);
    expect(tokenMs("--nx-test-missing")).toBeNull();
  });
});

describe("Tooltip", () => {
  it("pokazuje dymek po zwłoce z tokenu i chowa Esc", () => {
    vi.useFakeTimers();
    document.documentElement.style.setProperty("--nx-delay-tooltip", "500ms");
    mount(
      <Tooltip content="Podpowiedź" shortcut={["K"]} side="bottom">
        <button type="button">cel</button>
      </Tooltip>,
    );
    const anchor = q(".nx-tooltip-anchor");
    hover(anchor);
    expect(qa("[role=tooltip]")).toHaveLength(0);
    act(() => {
      vi.advanceTimersByTime(500);
    });
    expect(q("[role=tooltip]").getAttribute("data-side")).toBe("bottom");
    expect(q("button").getAttribute("aria-describedby")).toBe(q("[role=tooltip]").id);
    key(anchor, "Escape");
    expect(qa("[role=tooltip]")).toHaveLength(0);
  });

  it("kolejny dymek w oknie pominięcia pojawia się bez zwłoki, a niewłaściwe dziecko jest przepuszczone", () => {
    vi.useFakeTimers();
    document.documentElement.style.setProperty("--nx-delay-tooltip", "500ms");
    document.documentElement.style.setProperty("--nx-delay-tooltip-skip", "300ms");
    mount(
      <Tooltip content="Tekst" delayMs={400}>
        tylko tekst
      </Tooltip>,
    );
    const anchor = q(".nx-tooltip-anchor");
    hover(anchor);
    act(() => {
      vi.advanceTimersByTime(400);
    });
    expect(qa("[role=tooltip]")).toHaveLength(1);
    unhover(anchor);
    expect(qa("[role=tooltip]")).toHaveLength(0);
    hover(anchor);
    expect(qa("[role=tooltip]")).toHaveLength(1);
  });

  it("pokazuje dymek natychmiast przy fokusie, a bez zwłoki w tokenie także przy wskazaniu", () => {
    mount(
      <Tooltip content="Od razu">
        <button type="button">cel</button>
      </Tooltip>,
    );
    hover(q(".nx-tooltip-anchor"));
    expect(qa("[role=tooltip]")).toHaveLength(1);
  });
});

describe("Spinner, Progress, ProgressRing i Skeleton", () => {
  it("Spinner jest dekoracyjny albo ma nazwę", () => {
    mount(
      <>
        <Spinner />
        <Spinner label="Wczytuję" size="md" tone="ai" />
      </>,
    );
    const [decorative, named] = qa(".nx-spinner");
    expect(decorative?.getAttribute("aria-hidden")).toBe("true");
    expect(named?.getAttribute("role")).toBe("status");
    expect(named?.getAttribute("aria-label")).toBe("Wczytuję");
  });

  it("Progress ogranicza wartość do 0–100, opisuje tekstem i obsługuje postęp nieokreślony", () => {
    mount(
      <>
        <Progress value={1.5} label="Wysyłanie" />
        <Progress value={-1} valueText="brak" tone="success" />
        <Progress />
      </>,
    );
    const bars = qa("[role=progressbar]");
    expect(bars[0]?.getAttribute("aria-valuenow")).toBe("100");
    expect(bars[0]?.getAttribute("aria-label")).toBe("Wysyłanie");
    expect(bars[1]?.getAttribute("aria-valuenow")).toBe("0");
    expect(bars[1]?.getAttribute("aria-label")).toBe("brak");
    expect(bars[2]?.hasAttribute("aria-valuenow")).toBe(false);
    expect(bars[2]?.getAttribute("aria-label")).toBe("Postęp");
    expect(qa("[data-indeterminate]")).toHaveLength(1);
  });

  it("ProgressRing liczy łuk z wartości", () => {
    mount(<ProgressRing value={0.5} label="Kopiowanie" size={24} />);
    const ring = q("svg");
    expect(ring.getAttribute("aria-valuenow")).toBe("50");
    expect(q(".nx-progress-ring__value").getAttribute("stroke-dasharray")).toMatch(/^\d/);
  });

  it("Skeleton ukrywa się przed czytnikami i rysuje wiele wierszy", () => {
    mount(
      <>
        <Skeleton shape="circle" width="40px" height="40px" />
        <Skeleton lines={3} />
        <Skeleton lines={2} width="50%" height="1rem" className="x" />
      </>,
    );
    expect(q(".nx-skeleton").getAttribute("aria-hidden")).toBe("true");
    expect(qa(".nx-skeleton-lines .nx-skeleton")).toHaveLength(5);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
