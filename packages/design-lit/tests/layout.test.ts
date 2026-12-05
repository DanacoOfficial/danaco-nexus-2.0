// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/layout.test.ts
// Responsibility:   Implements layout.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import "../src/index.ts";
import type {
  AgentRun,
  NxAgentStatus,
  NxBeforeAfterCompare,
  NxPageTransition,
  NxSidePanel,
} from "../src/index.ts";
import { isReducedMotion, observeReducedMotion } from "../src/index.ts";
import { click, key, listen, mount, q, settle } from "./support/dom.ts";

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("nx-side-panel", () => {
  async function panel(): Promise<NxSidePanel> {
    return (await mount(
      `<nx-side-panel heading="Szczegóły" open width="400"><p>Treść</p><button slot="actions">Akcja</button></nx-side-panel>`,
    )) as NxSidePanel;
  }

  it("rysuje panel z uchwytem, nagłówkiem, działaniami i treścią", async () => {
    const element = await panel();
    const aside = q(element, "aside");
    expect(aside.getAttribute("aria-label")).toBe("Szczegóły");
    expect(aside.dataset["open"]).toBe("true");
    expect(aside.hasAttribute("inert")).toBe(false);
    expect(aside.style.getPropertyValue("--nx-side-panel-width")).toBe("400px");
    expect(q(element, ".nx-side-panel__header button").textContent).toBe("Akcja");
    expect(q(element, ".nx-side-panel__content").textContent).toContain("Treść");
    const handle = q(element, "[role=separator]");
    expect(handle.getAttribute("aria-valuenow")).toBe("400");
    element.open = false;
    await settle(element);
    expect(q(element, "aside").hasAttribute("inert")).toBe(true);
  });

  it("zmienia szerokość klawiszami strzałek, Home i End w granicach", async () => {
    const element = await panel();
    const resizes = listen<number>(element, "nx-resize");
    const handle = q(element, "[role=separator]");
    key(handle, "ArrowLeft");
    expect(element.width).toBe(416);
    key(handle, "ArrowRight");
    key(handle, "Home");
    expect(element.width).toBe(280);
    key(handle, "Home");
    key(handle, "End");
    expect(element.width).toBe(640);
    key(handle, "x");
    expect(resizes.details).toEqual([416, 400, 280, 640]);
  });

  it("zmienia szerokość przeciąganiem uchwytu", async () => {
    const element = await panel();
    const handle = q(element, "[role=separator]", HTMLElement);
    handle.setPointerCapture = () => undefined;
    const down = new Event("pointerdown", { bubbles: true }) as PointerEvent;
    Object.assign(down, { pointerId: 1, clientX: 500 });
    handle.dispatchEvent(down);
    const move = new Event("pointermove") as PointerEvent;
    Object.assign(move, { clientX: 450 });
    handle.dispatchEvent(move);
    expect(element.width).toBe(450);
    handle.dispatchEvent(new Event("pointerup"));
    Object.assign(move, { clientX: 100 });
    handle.dispatchEvent(move);
    expect(element.width).toBe(450);
  });

  it("zgłasza zamknięcie i pozwala anulować zmianę szerokości", async () => {
    const element = await panel();
    const closes = listen(element, "nx-close");
    click(q(element, "nx-icon-button button"));
    expect(closes.events).toHaveLength(1);
    element.addEventListener("nx-resize", (event) => {
      event.preventDefault();
    });
    key(q(element, "[role=separator]"), "ArrowLeft");
    expect(element.width).toBe(400);
  });
});

describe("elementy układu", () => {
  it("nx-stack i nx-cluster nadają sobie klasę, odstęp i wyrównanie bez przenoszenia dzieci", async () => {
    const stack = await mount(
      `<nx-stack gap="4" align="center"><span>A</span><span>B</span></nx-stack>`,
    );
    expect(stack.classList.contains("nx-stack")).toBe(true);
    expect(stack.style.getPropertyValue("--nx-stack-gap")).toBe("var(--nx-space-4)");
    expect(stack.getAttribute("data-align")).toBe("center");
    expect(stack.querySelectorAll(":scope > span")).toHaveLength(2);
    (stack as unknown as { gap: string; align: string }).gap = "";
    (stack as unknown as { gap: string; align: string }).align = "";
    await settle(stack);
    expect(stack.style.getPropertyValue("--nx-stack-gap")).toBe("");
    expect(stack.hasAttribute("data-align")).toBe(false);

    const cluster = await mount(`<nx-cluster gap="2" justify="between"><i>x</i></nx-cluster>`);
    expect(cluster.classList.contains("nx-cluster")).toBe(true);
    expect(cluster.style.getPropertyValue("--nx-cluster-gap")).toBe("var(--nx-space-2)");
    expect(cluster.getAttribute("data-justify")).toBe("between");
  });

  it("nx-stagger numeruje dzieci i obejmuje dodane później", async () => {
    const element = await mount(
      `<nx-stagger><p>1</p><p>2</p><p>3</p><p>4</p><p>5</p><p>6</p></nx-stagger>`,
    );
    const items = [...element.querySelectorAll<HTMLElement>("p")];
    expect(items.every((item) => item.classList.contains("nx-stagger-item"))).toBe(true);
    expect(items[0]?.style.getPropertyValue("--nx-stagger-delay")).toBe(
      "calc(var(--nx-stagger-step) * 0)",
    );
    expect(items[5]?.style.getPropertyValue("--nx-stagger-delay")).toBe(
      "calc(var(--nx-stagger-step) * 4)",
    );
    element.append(document.createElement("p"), document.createTextNode("tekst"));
    await Promise.resolve();
    await Promise.resolve();
    expect(element.querySelectorAll(".nx-stagger-item")).toHaveLength(7);
    element.remove();
  });

  it("nx-page-transition restartuje animację przy zmianie view-key, chyba że ruch jest ograniczony", async () => {
    const element = (await mount(
      `<nx-page-transition view-key="a"><p>A</p></nx-page-transition>`,
    )) as NxPageTransition;
    expect(element.classList.contains("nx-page-transition")).toBe(true);
    const rects = vi.spyOn(element, "getBoundingClientRect");
    element.viewKey = "b";
    await settle(element);
    expect(rects).toHaveBeenCalled();
    rects.mockClear();
    document.documentElement.dataset["reducedMotion"] = "true";
    element.viewKey = "c";
    await settle(element);
    expect(rects).not.toHaveBeenCalled();
  });

  it("transition używa View Transitions API tylko przy pełnym ruchu", async () => {
    const element = (await mount(
      `<nx-page-transition view-key="a"></nx-page-transition>`,
    )) as NxPageTransition;
    const update = vi.fn();
    await element.transition(update);
    expect(update).toHaveBeenCalledTimes(1);
    const start = vi.fn((callback: () => void) => {
      callback();
      return { updateCallbackDone: Promise.resolve() };
    });
    Object.defineProperty(document, "startViewTransition", { value: start, configurable: true });
    await element.transition(update);
    expect(start).toHaveBeenCalledTimes(1);
    document.documentElement.dataset["reducedMotion"] = "true";
    await element.transition(update);
    expect(start).toHaveBeenCalledTimes(1);
    Reflect.deleteProperty(document, "startViewTransition");
  });
});

describe("ograniczony ruch", () => {
  it("przełącznik konta ma pierwszeństwo przed ustawieniem systemu", () => {
    vi.stubGlobal("matchMedia", () => ({
      matches: true,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    }));
    expect(isReducedMotion()).toBe(true);
    document.documentElement.dataset["reducedMotion"] = "false";
    expect(isReducedMotion()).toBe(false);
    document.documentElement.dataset["reducedMotion"] = "true";
    expect(isReducedMotion()).toBe(true);
    document.documentElement.removeAttribute("data-reduced-motion");
  });

  it("bez matchMedia ruch nie jest ograniczony, a obserwator zgłasza zmiany atrybutu", async () => {
    vi.stubGlobal("matchMedia", undefined);
    expect(isReducedMotion()).toBe(false);
    const seen: boolean[] = [];
    const stop = observeReducedMotion((reduced) => seen.push(reduced));
    document.documentElement.dataset["reducedMotion"] = "true";
    await Promise.resolve();
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(seen.at(-1)).toBe(true);
    stop();
    document.documentElement.removeAttribute("data-reduced-motion");
  });

  it("obserwator nasłuchuje też zmian ustawienia systemu", () => {
    const listeners: (() => void)[] = [];
    let removed = 0;
    vi.stubGlobal("matchMedia", () => ({
      matches: false,
      addEventListener: (_: string, listener: () => void) => listeners.push(listener),
      removeEventListener: () => (removed += 1),
    }));
    const seen: boolean[] = [];
    const stop = observeReducedMotion((reduced) => seen.push(reduced));
    listeners[0]?.();
    expect(seen).toEqual([false]);
    stop();
    expect(removed).toBe(1);
  });
});

function run(overrides: Partial<AgentRun> = {}): AgentRun {
  return {
    id: "r1",
    state: "running",
    startedAt: new Date(Date.now() - 65_000).toISOString(),
    steps: [
      { id: "s1", label: "Czytam plik", state: "done", durationMs: 1200, tool: "files" },
      {
        id: "s2",
        label: "Piszę raport",
        state: "running",
        progress: 0.4,
        detail: "40%",
        log: [{ at: "12:00", text: "start" }],
      },
      { id: "s3", label: "Wysyłam", state: "queued" },
    ],
    ...overrides,
  };
}

describe("nx-agent-status", () => {
  async function status(value: AgentRun, attributes = ""): Promise<NxAgentStatus> {
    const element = (await mount(
      `<nx-agent-status ${attributes}></nx-agent-status>`,
    )) as NxAgentStatus;
    element.run = value;
    await settle(element);
    return element;
  }

  it("pokazuje bieżący krok, zegar i rozwinięte kroki w trakcie pracy", async () => {
    const element = await status(run());
    expect(q(element, ".nx-agent-status__heading").textContent).toBe("Piszę raport · krok 2 z 3");
    expect(q(element, ".nx-agent-status__clock").textContent).toBe("01:05");
    expect(element.querySelectorAll(".nx-agent-status__step")).toHaveLength(3);
    expect(q(element, ".nx-agent-status").getAttribute("role")).toBe("status");
    expect(q(element, ".nx-agent-status__log").textContent).toContain("12:00  start");
    expect(q(element, ".nx-agent-status__step-meta").textContent).toBe("1.2 s");
    expect(q(element, "nx-progress").getAttribute("tone")).toBe("ai");
  });

  it("zegar tyka co sekundę podczas pracy i staje po jej zakończeniu", async () => {
    vi.useFakeTimers({ now: new Date("2026-01-01T00:00:00Z") });
    const element = await status(run({ startedAt: "2026-01-01T00:00:00Z" }));
    vi.advanceTimersByTime(3000);
    await settle(element);
    expect(q(element, ".nx-agent-status__clock").textContent).toBe("00:03");
    element.run = run({ state: "done", durationMs: 125_000 });
    await settle(element);
    expect(q(element, ".nx-agent-status__clock").textContent).toBe("02:05");
    vi.advanceTimersByTime(5000);
    expect(q(element, ".nx-agent-status__clock").textContent).toBe("02:05");
    element.remove();
  });

  it("zgłasza zatrzymanie i zwija oraz rozwija kroki", async () => {
    const element = await status(run());
    const stops = listen(element, "nx-stop");
    const expansions = listen<boolean>(element, "nx-expanded-change");
    click(q(element, ".nx-agent-status__header nx-button button"));
    expect(stops.events).toHaveLength(1);
    const toggle = () => q(element, ".nx-agent-status__header nx-icon-button button");
    expect(toggle().getAttribute("aria-expanded")).toBe("true");
    click(toggle());
    await settle(element);
    expect(element.querySelector(".nx-agent-status__steps")).toBeNull();
    expect(toggle().getAttribute("aria-label")).toBe("Rozwiń kroki");
    click(toggle());
    await settle(element);
    expect(expansions.details).toEqual([false, true]);
    expect(element.querySelector(".nx-agent-status__steps")).toBeTruthy();
  });

  it("w kolejce pokazuje pozycję i anulowanie; po zatrzymaniu wznowienie", async () => {
    const queued = await status(
      run({ state: "queued", queuePosition: 2, steps: [{ id: "a", label: "A", state: "queued" }] }),
      "can-cancel",
    );
    expect(q(queued, ".nx-agent-status__heading").textContent).toBe(
      "W kolejce · przed tym zadaniem: 2",
    );
    expect(hasSteps(queued)).toBe(false);
    const cancels = listen(queued, "nx-cancel");
    click(q(queued, ".nx-agent-status__header nx-button button"));
    expect(cancels.events).toHaveLength(1);
    queued.run = run({ state: "queued", steps: [] });
    await settle(queued);
    expect(q(queued, ".nx-agent-status__heading").textContent).toBe("W kolejce");

    const stopped = await status(run({ state: "stopped" }), "can-resume expanded");
    expect(q(stopped, ".nx-agent-status__heading").textContent).toContain(
      "Zatrzymano na kroku 2 z 3",
    );
    const resumes = listen(stopped, "nx-resume");
    click(q(stopped, ".nx-agent-status__header nx-button button"));
    expect(resumes.events).toHaveLength(1);
    expect(q(stopped, ".nx-agent-status__state").dataset["tone"]).toBe("warning");
  });

  it("błąd kroku daje alert z działaniami, ponowieniem i pominięciem", async () => {
    let custom = 0;
    const failed = run({
      state: "error",
      steps: [
        {
          id: "e1",
          label: "Krok",
          state: "error",
          error: {
            message: "Brak dostępu",
            actions: [
              { label: "Zaloguj", onSelect: () => (custom += 1), primary: true },
              { label: "Inne", onSelect: () => (custom += 10) },
            ],
          },
          log: [{ at: "1", text: "x" }],
        },
      ],
    });
    const element = await status(failed, "can-retry can-skip");
    expect(q(element, ".nx-agent-status").getAttribute("role")).toBe("alert");
    expect(q(element, ".nx-agent-status__heading").textContent).toBe("Krok nie powiódł się");
    const retries = listen<string>(element, "nx-retry-step");
    const skips = listen<string>(element, "nx-skip-step");
    const buttons = element.querySelectorAll(".nx-agent-status__error-actions nx-button button");
    for (const button of buttons) click(button);
    expect(custom).toBe(11);
    expect(retries.details).toEqual(["e1"]);
    expect(skips.details).toEqual(["e1"]);
    expect(q(element, ".nx-agent-status__state").dataset["tone"]).toBe("danger");
  });

  it("czeka na decyzję i zgłasza odpowiedź", async () => {
    const element = await status(
      run({
        state: "awaiting-input",
        question: {
          text: "Którą wersję?",
          options: [
            { label: "Nową", value: "n" },
            { label: "Starą", value: "s" },
          ],
        },
      }),
    );
    expect(q(element, ".nx-agent-status__heading").textContent).toBe("Którą wersję?");
    const answers = listen<string>(element, "nx-answer");
    const options = element.querySelectorAll(".nx-agent-status__question nx-button");
    expect(options[0]?.getAttribute("variant")).toBe("primary");
    click(q(options[1] as Element, "button"));
    expect(answers.details).toEqual(["s"]);
    element.run = run({ state: "awaiting-input", steps: [] });
    await settle(element);
    expect(q(element, ".nx-agent-status__heading").textContent).toBe("Czekam na decyzję");
    expect(element.querySelector(".nx-agent-status__question")).toBeNull();
  });

  it("opisuje stan zakończony i pracę bez bieżącego kroku", async () => {
    const done = await status(
      run({
        state: "done",
        durationMs: 3000,
        steps: run().steps.map((step) => ({ ...step, state: "done" as const })),
      }),
    );
    expect(q(done, ".nx-agent-status__heading").textContent).toBe("Zakończono: 3 kroków");
    expect(q(done, ".nx-agent-status__state").dataset["tone"]).toBe("success");
    expect(done.querySelector(".nx-agent-status__steps")).toBeNull();
    const idle = await status(run({ steps: [{ id: "a", label: "A", state: "skipped" }] }));
    expect(q(idle, ".nx-agent-status__heading").textContent).toBe("Pracuję… · krok 0 z 1");
  });
});

function hasSteps(node: Element): boolean {
  return node.querySelector(".nx-agent-status__steps") !== null;
}

describe("nx-before-after-compare", () => {
  async function compare(attributes = ""): Promise<NxBeforeAfterCompare> {
    return (await mount(
      `<nx-before-after-compare before-url="/p.png" after-url="/a.png" before-alt="Przed" after-alt="Po" ${attributes}></nx-before-after-compare>`,
    )) as NxBeforeAfterCompare;
  }

  it("rysuje oba obrazy, plakietki i uchwyt w środku", async () => {
    const element = await compare('height="300px"');
    const images = element.querySelectorAll<HTMLImageElement>("img");
    expect(images).toHaveLength(2);
    expect(images[1]?.style.getPropertyValue("clip-path")).toBe("inset(0 50% 0 0)");
    const handle = q(element, "[role=slider]");
    expect(handle.getAttribute("aria-valuenow")).toBe("50");
    expect(handle.style.getPropertyValue("inset-inline-start")).toBe("50%");
    expect(q(element, ".nx-compare").style.getPropertyValue("--nx-compare-height")).toBe("300px");
  });

  it("w trybie tylko wynik nie ma uchwytu ani obrazu przed", async () => {
    const element = await compare("result-only");
    expect(element.querySelectorAll("img")).toHaveLength(1);
    expect(element.querySelector("[role=slider]")).toBeNull();
  });

  it("przesuwa podział klawiszami o 5% i do krańców", async () => {
    const element = await compare();
    const changes = listen<number>(element, "nx-position-change");
    const handle = () => q(element, "[role=slider]");
    key(handle(), "ArrowRight");
    expect(element.position).toBeCloseTo(0.55);
    key(handle(), "ArrowLeft");
    key(handle(), "Home");
    expect(element.position).toBe(0);
    key(handle(), "ArrowLeft");
    expect(element.position).toBe(0);
    key(handle(), "End");
    expect(element.position).toBe(1);
    key(handle(), "x");
    expect(changes.details).toHaveLength(5);
  });

  it("przesuwa podział przeciąganiem z uwzględnieniem szerokości obszaru", async () => {
    const element = await compare();
    const area = q(element, ".nx-compare");
    area.getBoundingClientRect = () => ({ left: 100, width: 200 }) as DOMRect;
    const handle = q(element, "[role=slider]", HTMLElement);
    handle.setPointerCapture = () => undefined;
    handle.hasPointerCapture = () => true;
    const down = new Event("pointerdown") as PointerEvent;
    Object.assign(down, { pointerId: 1, clientX: 150 });
    handle.dispatchEvent(down);
    expect(element.position).toBe(0.25);
    const move = new Event("pointermove") as PointerEvent;
    Object.assign(move, { pointerId: 1, clientX: 250 });
    handle.dispatchEvent(move);
    expect(element.position).toBe(0.75);
    handle.hasPointerCapture = () => false;
    Object.assign(move, { clientX: 100 });
    handle.dispatchEvent(move);
    expect(element.position).toBe(0.75);
    area.getBoundingClientRect = () => ({ left: 0, width: 0 }) as DOMRect;
    handle.hasPointerCapture = () => true;
    handle.dispatchEvent(move);
    expect(element.position).toBe(0.75);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
