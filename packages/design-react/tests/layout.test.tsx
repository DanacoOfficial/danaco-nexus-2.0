// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/layout.test.tsx
// Responsibility:   Implements layout.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { act, useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AgentStatus,
  BeforeAfterCompare,
  Cluster,
  PageTransition,
  SidePanel,
  Stack,
  Stagger,
  formatClock,
  staggerDelay,
  type AgentRun,
} from "../src/index.ts";
import { click, key, matchMedia, mount, pointerEvent, q, qa, fire } from "./support/dom.tsx";

afterEach(() => {
  vi.useRealTimers();
});

describe("Stack i Cluster", () => {
  it("ustawiają odstęp z tokenu i wyrównanie", () => {
    mount(
      <>
        <Stack as="section" gap="4" align="center">
          <span />
        </Stack>
        <Cluster gap="2" justify="between">
          <span />
        </Cluster>
        <Stack />
        <Cluster />
      </>,
    );
    expect(q("section").getAttribute("data-align")).toBe("center");
    expect(q("section").style.getPropertyValue("--nx-stack-gap")).toBe("var(--nx-space-4)");
    expect(q(".nx-cluster").style.getPropertyValue("--nx-cluster-gap")).toBe("var(--nx-space-2)");
    expect(q(".nx-cluster").getAttribute("data-justify")).toBe("between");
  });
});

describe("Stagger", () => {
  it("nadaje elementom rosnące opóźnienie, najwyżej cztery kroki, i pomija węzły tekstowe", () => {
    expect(staggerDelay(10)).toEqual({ "--nx-stagger-delay": "calc(var(--nx-stagger-step) * 4)" });
    mount(
      <Stagger as="ul">
        <li style={{ color: "red" }}>a</li>
        <li className="x">b</li>
        tekst
        <li>c</li>
        <li>d</li>
        <li>e</li>
        <li>f</li>
      </Stagger>,
    );
    const items = qa("li");
    expect(items[0]?.className).toBe("nx-stagger-item");
    expect(items[0]?.style.color).toBe("red");
    expect(items[1]?.className).toBe("x nx-stagger-item");
    expect(items[5]?.style.getPropertyValue("--nx-stagger-delay")).toContain("* 4");
  });
});

describe("PageTransition", () => {
  it("zmienia treść od razu, gdy ruch jest ograniczony, i z View Transitions API, gdy jest dostępne", () => {
    matchMedia(true);
    const m = mount(<PageTransition viewKey="a">pierwszy</PageTransition>);
    m.rerender(<PageTransition viewKey="b">drugi</PageTransition>);
    expect(q(".nx-page-transition").textContent).toBe("drugi");

    matchMedia(false);
    const start = vi.fn((update: () => void) => {
      update();
    });
    Object.defineProperty(document, "startViewTransition", { value: start, configurable: true });
    m.rerender(<PageTransition viewKey="c">trzeci</PageTransition>);
    expect(start).toHaveBeenCalledTimes(1);
    expect(q(".nx-page-transition").textContent).toBe("trzeci");
    m.rerender(<PageTransition viewKey="c">trzeci zmieniony</PageTransition>);
    expect(start).toHaveBeenCalledTimes(1);
    Reflect.deleteProperty(document, "startViewTransition");
  });
});

describe("SidePanel", () => {
  function Host({ open = true }: { open?: boolean }) {
    const [width, setWidth] = useState(360);
    return (
      <SidePanel
        heading="Szczegóły"
        open={open}
        width={width}
        onResize={setWidth}
        onClose={() => undefined}
        actions={<span>akcja</span>}
      >
        treść
      </SidePanel>
    );
  }

  it("zmienia szerokość strzałkami, Home i End w granicach oraz ignoruje inne klawisze", () => {
    mount(<Host />);
    const handle = q("[role=separator]");
    key(handle, "ArrowLeft");
    expect(handle.getAttribute("aria-valuenow")).toBe("376");
    key(handle, "ArrowRight");
    key(handle, "ArrowRight");
    expect(handle.getAttribute("aria-valuenow")).toBe("344");
    key(handle, "Home");
    expect(handle.getAttribute("aria-valuenow")).toBe("280");
    key(handle, "Home");
    key(handle, "End");
    expect(handle.getAttribute("aria-valuenow")).toBe("640");
    key(handle, "x");
    expect(q("aside").style.getPropertyValue("--nx-side-panel-width")).toBe("640px");
  });

  it("zmienia szerokość przeciąganiem", () => {
    mount(<Host />);
    const handle = q("[role=separator]");
    handle.setPointerCapture = () => undefined;
    fire(handle, pointerEvent("pointerdown", { clientX: 500 }));
    fire(handle, pointerEvent("pointermove", { clientX: 450 }));
    expect(handle.getAttribute("aria-valuenow")).toBe("410");
    fire(handle, pointerEvent("pointerup"));
    fire(handle, pointerEvent("pointermove", { clientX: 300 }));
    expect(handle.getAttribute("aria-valuenow")).toBe("410");
  });

  it("zamknięty panel jest nieaktywny i ma przycisk zamknięcia", () => {
    mount(<Host open={false} />);
    expect(q("aside").getAttribute("data-open")).toBe("false");
    expect(q("aside").hasAttribute("inert")).toBe(true);
    expect(q("button[aria-label='Zamknij panel']")).toBeTruthy();
  });
});

function run(overrides: Partial<AgentRun> = {}): AgentRun {
  return {
    id: "r1",
    state: "running",
    startedAt: new Date(Date.now() - 65_000).toISOString(),
    steps: [
      { id: "s1", label: "Wczytanie", state: "done", durationMs: 1200, tool: "files" },
      {
        id: "s2",
        label: "Analiza",
        state: "running",
        progress: 0.4,
        detail: "tabela 2",
        log: [{ at: "10:00", text: "start" }],
      },
      { id: "s3", label: "Zapis", state: "queued" },
    ],
    ...overrides,
  };
}

describe("AgentStatus", () => {
  const handlers = () => ({
    onStop: vi.fn(),
    onResume: vi.fn(),
    onCancel: vi.fn(),
    onRetryStep: vi.fn(),
    onSkipStep: vi.fn(),
    onAnswer: vi.fn(),
  });

  it("formatuje zegar mm:ss", () => {
    expect(formatClock(65_000)).toBe("01:05");
    expect(formatClock(-5)).toBe("00:00");
  });

  it("w trakcie pracy pokazuje krok bieżący, zegar liczony od startu, postęp i dziennik oraz zatrzymuje", () => {
    vi.useFakeTimers();
    const h = handlers();
    mount(<AgentStatus run={run()} {...h} />);
    expect(q(".nx-agent-status__heading").textContent).toBe("Analiza · krok 2 z 3");
    expect(q(".nx-agent-status__clock").textContent).toBe("01:05");
    act(() => {
      vi.advanceTimersByTime(2000);
    });
    expect(q(".nx-agent-status__clock").textContent).toBe("01:07");
    expect(q("[role=progressbar]").getAttribute("aria-valuenow")).toBe("40");
    expect(q(".nx-agent-status__log").textContent).toBe("10:00  start");
    expect(q(".nx-agent-status__step-meta").textContent).toBe("1.2 s");
    click(qa("button").find((b) => b.textContent.includes("Zatrzymaj")) as Element);
    expect(h.onStop).toHaveBeenCalled();
  });

  it("zwija i rozwija kroki, także z zewnątrz", () => {
    const onExpandedChange = vi.fn();
    const m = mount(
      <AgentStatus run={run()} onStop={() => undefined} onExpandedChange={onExpandedChange} />,
    );
    click(q("button[aria-label='Zwiń kroki']"));
    expect(qa(".nx-agent-status__steps")).toHaveLength(0);
    expect(onExpandedChange).toHaveBeenCalledWith(false);
    m.rerender(<AgentStatus run={run()} onStop={() => undefined} expanded />);
    expect(qa(".nx-agent-status__steps")).toHaveLength(1);
  });

  it("pokazuje błąd kroku z działaniami, ponowieniem i pominięciem", () => {
    const h = handlers();
    const action = vi.fn();
    mount(
      <AgentStatus
        run={run({
          state: "error",
          steps: [
            {
              id: "s1",
              label: "Zapis",
              state: "error",
              error: {
                message: "Brak miejsca",
                actions: [
                  { label: "Zwolnij", onSelect: action, primary: true },
                  { label: "Inne", onSelect: action },
                ],
              },
            },
          ],
        })}
        {...h}
      />,
    );
    expect(q(".nx-agent-status").getAttribute("role")).toBe("alert");
    expect(q(".nx-agent-status__heading").textContent).toBe("Krok nie powiódł się");
    for (const button of qa(".nx-agent-status__error-actions button")) click(button);
    expect(action).toHaveBeenCalledTimes(2);
    expect(h.onRetryStep).toHaveBeenCalledWith("s1");
    expect(h.onSkipStep).toHaveBeenCalledWith("s1");
  });

  it("obsługuje kolejkę, zatrzymanie, zakończenie i pytanie do użytkownika", () => {
    const h = handlers();
    const m = mount(
      <AgentStatus run={run({ state: "queued", queuePosition: 2, steps: [] })} {...h} />,
    );
    expect(q(".nx-agent-status__heading").textContent).toBe("W kolejce · przed tym zadaniem: 2");
    click(qa("button").find((b) => b.textContent === "Anuluj") as Element);
    expect(h.onCancel).toHaveBeenCalled();
    m.rerender(<AgentStatus run={run({ state: "queued", steps: [] })} {...h} />);
    expect(q(".nx-agent-status__heading").textContent).toBe("W kolejce");
    m.rerender(<AgentStatus run={run({ state: "stopped" })} {...h} />);
    expect(q(".nx-agent-status__heading").textContent).toContain("Zatrzymano na kroku 2 z 3");
    click(qa("button").find((b) => b.textContent === "Wznów") as Element);
    expect(h.onResume).toHaveBeenCalled();
    m.rerender(<AgentStatus run={run({ state: "done", durationMs: 90_000 })} {...h} />);
    expect(q(".nx-agent-status__heading").textContent).toBe("Zakończono: 3 kroków");
    expect(q(".nx-agent-status__clock").textContent).toBe("01:30");
    m.rerender(
      <AgentStatus
        run={run({
          state: "awaiting-input",
          question: {
            text: "Którą wersję zapisać?",
            options: [
              { label: "Nową", value: "new" },
              { label: "Starą", value: "old" },
            ],
          },
        })}
        {...h}
      />,
    );
    expect(q(".nx-agent-status__heading").textContent).toBe("Którą wersję zapisać?");
    click(qa(".nx-agent-status__question button")[1] as Element);
    expect(h.onAnswer).toHaveBeenCalledWith("old");
    m.rerender(<AgentStatus run={run({ state: "awaiting-input" })} {...h} />);
    expect(q(".nx-agent-status__heading").textContent).toBe("Czekam na decyzję");
  });

  it("pomija ruch zegara poza stanem pracy, a krok pominięty i oczekujący ma własne opisy", () => {
    mount(
      <AgentStatus
        run={run({
          state: "done",
          steps: [
            { id: "a", label: "A", state: "skipped" },
            { id: "b", label: "B", state: "queued" },
          ],
        })}
        onStop={() => undefined}
        expanded
      />,
    );
    expect(q("[data-state=skipped]")).toBeTruthy();
    expect(q("[data-state=queued]").textContent).toContain("w kolejce");
    expect(qa("button").some((b) => b.textContent === "Zatrzymaj")).toBe(false);
  });
});

describe("BeforeAfterCompare", () => {
  const props = { beforeUrl: "/a.png", afterUrl: "/b.png", beforeAlt: "Przed", afterAlt: "Po" };

  it("ma suwak sterowany klawiaturą w granicach 0–100%", () => {
    const onPositionChange = vi.fn();
    mount(<BeforeAfterCompare {...props} onPositionChange={onPositionChange} height="200px" />);
    const slider = q("[role=slider]");
    expect(slider.getAttribute("aria-valuenow")).toBe("50");
    key(slider, "ArrowRight");
    expect(slider.getAttribute("aria-valuenow")).toBe("55");
    key(slider, "ArrowLeft");
    key(slider, "Home");
    expect(slider.getAttribute("aria-valuenow")).toBe("0");
    key(slider, "End");
    key(slider, "ArrowRight");
    expect(slider.getAttribute("aria-valuenow")).toBe("100");
    key(slider, "x");
    expect(onPositionChange).toHaveBeenLastCalledWith(1);
    expect(q(".nx-compare").style.getPropertyValue("--nx-compare-height")).toBe("200px");
  });

  it("ustawia podział z położenia wskaźnika, tylko podczas przeciągania", () => {
    mount(<BeforeAfterCompare {...props} />);
    const area = q(".nx-compare");
    area.getBoundingClientRect = () => ({
      left: 100,
      width: 200,
      top: 0,
      right: 300,
      bottom: 50,
      height: 50,
      x: 100,
      y: 0,
      toJSON: () => ({}),
    });
    const slider = q("[role=slider]");
    let captured = false;
    slider.setPointerCapture = () => {
      captured = true;
    };
    slider.hasPointerCapture = () => captured;
    fire(slider, pointerEvent("pointerdown", { clientX: 250 }));
    expect(slider.getAttribute("aria-valuenow")).toBe("75");
    fire(slider, pointerEvent("pointermove", { clientX: 150 }));
    expect(slider.getAttribute("aria-valuenow")).toBe("25");
    captured = false;
    fire(slider, pointerEvent("pointermove", { clientX: 290 }));
    expect(slider.getAttribute("aria-valuenow")).toBe("25");
  });

  it("ignoruje wskaźnik przy zerowej szerokości, a kontrolowana pozycja ma pierwszeństwo", () => {
    const m = mount(<BeforeAfterCompare {...props} position={0.2} />);
    expect(q("[role=slider]").getAttribute("aria-valuenow")).toBe("20");
    const slider = q("[role=slider]");
    slider.setPointerCapture = () => undefined;
    fire(slider, pointerEvent("pointerdown", { clientX: 10 }));
    expect(slider.getAttribute("aria-valuenow")).toBe("20");
    m.rerender(<BeforeAfterCompare {...props} resultOnly />);
    expect(qa("[role=slider]")).toHaveLength(0);
    expect(qa("img")).toHaveLength(1);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
