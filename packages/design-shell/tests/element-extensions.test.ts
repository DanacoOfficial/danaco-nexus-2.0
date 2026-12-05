// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/element-extensions.test.ts
// Responsibility:   Implements element-extensions.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import "../src/element/index.ts";
import {
  publishShell,
  type ExtensionDeclaration,
  type Placement,
  type ShellContext,
} from "../src/core/index.ts";
import { resetTabState } from "../src/core/extensions.ts";
import type { NxExtensionResult, NxExtensionSlot } from "../src/element/index.ts";
import { freeContext, jsonResponse, premiumContext } from "./support/fixtures.ts";
import { click, listen, q } from "../../design-lit/tests/support/dom.ts";
import { mountElement, update } from "./support/lit-mount.ts";

const PLACEMENTS: Placement[] = [
  "toolbar",
  "context_menu",
  "side_panel",
  "empty_state",
  "search_results",
  "dashboard_card",
];

function declaration(placement: Placement, behavior: "hidden" | "teaser"): ExtensionDeclaration {
  return {
    id: "mail.message.actions",
    app: "mail",
    place: { surface: "web", view: "message", anchor: "toolbar", placement },
    free_behavior: behavior,
  };
}

beforeEach(() => {
  resetTabState();
  publishShell({ currentApp: "mail", context: null });
});
afterEach(() => {
  vi.unstubAllGlobals();
  publishShell({ currentApp: null, context: null });
});

function slot(
  context: ShellContext | null,
  placement: Placement,
  behavior: "hidden" | "teaser" = "hidden",
) {
  return mountElement<NxExtensionSlot>(
    "nx-extension-slot",
    { context, declaration: declaration(placement, behavior), teaserLabel: "Podsumuj wiadomość" },
    { point: "mail.message.actions", placement, "context-type": "message", "context-id": "m-1" },
  );
}

function all(root: ParentNode, selector: string): HTMLElement[] {
  return [...root.querySelectorAll<HTMLElement>(selector)];
}

describe("nx-extension-slot: brak węzła", () => {
  it.each(PLACEMENTS)(
    "Free + hidden, placement %s: element nie ma potomków ani cienia z treścią",
    async (placement) => {
      const el = await slot(freeContext(), placement);
      expect(el.childElementCount).toBe(0);
      expect(el.shadowRoot?.childElementCount ?? 0).toBe(0);
    },
  );

  it("konto Free z błędnym wpisem extensions nadal nie ma węzła ani żądań", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const wrong = {
      ...freeContext(),
      services: ["agent"],
      extensions: premiumContext().extensions,
    };
    const el = await slot(wrong, "toolbar");
    expect(el.childElementCount).toBe(0);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("nx-extension-slot: zaślepka", () => {
  it("Free + teaser: przycisk z odznaką, jedno viewed na kartę i activated po kliknięciu z from", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse({}, 204)));
    vi.stubGlobal("fetch", fetchMock);
    const el = await slot(freeContext(), "toolbar", "teaser");
    const button = q(el, "[data-testid=trigger] button");
    expect(button.textContent).toContain("Podsumuj wiadomość");
    expect(button.textContent).toContain("Premium");
    el.requestUpdate();
    await update(el);
    await slot(freeContext(), "toolbar", "teaser");
    await vi.waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(1);
    });
    click(button);
    await vi.waitFor(() => {
      expect(assign).toHaveBeenCalledWith(
        "https://home.danaco-nexus.pl/premium?from=mail.message.actions",
      );
    });
    const kinds = fetchMock.mock.calls.map(
      (call) => (JSON.parse(call[1]?.body as string) as { kind: string }).kind,
    );
    expect(kinds).toEqual(["viewed", "activated"]);
  });
});

describe("nx-extension-slot: tryb aktywny", () => {
  const PREMIUM = premiumContext();

  function stubAgentFetch() {
    const fetchMock = vi.fn<typeof fetch>(() =>
      Promise.resolve(
        jsonResponse({ run_id: "r1", events_url: "/api/agent/v1/runs/r1/events" }, 202),
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    return fetchMock;
  }

  it.each(PLACEMENTS)("placement %s rysuje działanie z kontekstu", async (placement) => {
    const el = await slot(PREMIUM, placement);
    expect(q(el, `.nx-extension-slot[data-placement=${placement}]`).textContent).toContain(
      "Podsumuj",
    );
  });

  it("dashboard_card ma nagłówek Agent Nexus, a context_menu etykietę grupy", async () => {
    const card = await slot(PREMIUM, "dashboard_card");
    expect(q(card, ".nx-extension-slot__title").textContent.trim()).toBe("Agent Nexus");
    const menu = await slot(PREMIUM, "context_menu");
    expect(q(menu, "[role=group]").getAttribute("aria-label")).toBe("Nexus Premium");
  });

  it("kliknięcie wysyła zdarzenie, jedno POST do usługi i otwiera panel wyniku", async () => {
    const fetchMock = stubAgentFetch();
    vi.stubGlobal(
      "EventSource",
      class {
        onerror = null;
        addEventListener(): void {}
        close(): void {}
      },
    );
    const el = await slot(PREMIUM, "toolbar");
    const seen = listen<{ extensionId: string; point: string; context: unknown }>(
      el,
      "nexus-extension-invoke",
    );
    click(q(el, ".nx-extension-slot nx-button button"));
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-extension-result")).toBeTruthy();
    });
    expect(seen.details).toEqual([
      {
        extensionId: "agent.mail.summarize",
        point: "mail.message.actions",
        context: { app: "mail", type: "message", id: "m-1" },
      },
    ]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0]?.[0]).toBe("https://agent.danaco-nexus.pl/api/agent/v1/actions");
    click(q(el, "[aria-label='Zamknij panel wyniku']"));
    await update(el);
    expect(el.querySelector(".nx-extension-result")).toBeNull();
  });

  it("anulowane zdarzenie nie wysyła żądania", async () => {
    const fetchMock = stubAgentFetch();
    const el = await slot(PREMIUM, "empty_state");
    el.addEventListener("nexus-extension-invoke", (event) => {
      event.preventDefault();
    });
    click(q(el, ".nx-extension-slot nx-button button"));
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("błąd sieci pokazuje panel z komunikatem o niepowodzeniu", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.reject(new TypeError("sieć"))),
    );
    const el = await slot(PREMIUM, "toolbar");
    click(q(el, ".nx-extension-slot nx-button button"));
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-extension-result__text").textContent).toBe(
        "Nie udało się wykonać działania. Spróbuj ponownie.",
      );
    });
  });

  it("odpowiedź 402 trafia do powłoki jako problem i nie otwiera panelu", async () => {
    const listener = vi.fn();
    window.addEventListener("nexus-problem", listener);
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(jsonResponse({ type: "premium-required" }, 402))),
    );
    const el = await slot(PREMIUM, "toolbar");
    click(q(el, ".nx-extension-slot nx-button button"));
    await vi.waitFor(() => {
      expect(listener).toHaveBeenCalledTimes(1);
    });
    expect(el.querySelector(".nx-extension-result")).toBeNull();
    window.removeEventListener("nexus-problem", listener);
  });

  it("nadmiar działań w toolbar trafia do menu Więcej", async () => {
    const context = premiumContext();
    const base = context.extensions[0];
    if (base === undefined) throw new Error("brak wpisu");
    context.extensions = ["a", "b", "c", "d", "e"].map((id) => ({
      ...base,
      id: `agent.${id}`,
      label: `Działanie ${id}`,
    }));
    const el = await slot(context, "toolbar");
    expect(
      all(el, ".nx-extension-slot nx-button button").map((node) => node.textContent.trim()),
    ).toEqual(["Działanie a", "Działanie b", "Działanie c", "Więcej"]);
    click(q(el, ".nx-extension-slot nx-menu nx-button button"));
    await update(el);
    expect(all(el, "[role=menuitem]").map((node) => node.textContent.trim())).toEqual([
      "Działanie d",
      "Działanie e",
    ]);
  });

  it("korzysta z kontekstu opublikowanego przez powłokę, gdy nie podano własnego", async () => {
    publishShell({ currentApp: "mail", context: PREMIUM });
    const el = await mountElement<NxExtensionSlot>(
      "nx-extension-slot",
      {},
      {
        point: "mail.message.actions",
        placement: "toolbar",
        "context-type": "message",
        "context-id": "m-1",
      },
    );
    expect(q(el, ".nx-extension-slot").textContent).toContain("Podsumuj");
    publishShell({ currentApp: "mail", context: freeContext() });
    await update(el);
    expect(el.querySelector(".nx-extension-slot")).toBeNull();
    el.remove();
    publishShell({ currentApp: "mail", context: PREMIUM });
  });
});

describe("nx-extension-result", () => {
  function fakeFactory() {
    const handlers = new Map<string, (event: MessageEvent<string>) => void>();
    const source = {
      addEventListener: (type: string, listener: (event: MessageEvent<string>) => void) =>
        void handlers.set(type, listener),
      close: vi.fn(),
      onerror: null,
    };
    return {
      factory: () => source,
      emit: (type: string, data: string) => handlers.get(type)?.({ data } as MessageEvent<string>),
    };
  }

  it("pokazuje postęp, tekst ze strumienia i zakończenie", async () => {
    const fake = fakeFactory();
    const el = await mountElement<NxExtensionResult>(
      "nx-extension-result",
      { sourceFactory: fake.factory },
      { "events-url": "https://agent.danaco-nexus.pl/e" },
    );
    expect(q(el, ".nx-extension-result").getAttribute("aria-label")).toBe("Wynik działania");
    expect(q(el, ".nx-extension-result__text").textContent).toContain("Agent pracuje nad wynikiem");
    fake.emit("delta", JSON.stringify({ text: "Streszczenie" }));
    await update(el);
    expect(all(el, ".nx-extension-result__text").at(-1)?.textContent).toBe("Streszczenie");
    fake.emit("done", "");
    await update(el);
    expect(q(el, ".nx-extension-result").getAttribute("data-status")).toBe("done");
    el.remove();
  });

  it("brak adresu strumienia daje stan niepowodzenia i własny tytuł", async () => {
    const el = await mountElement<NxExtensionResult>("nx-extension-result", {
      heading: "Własny tytuł",
    });
    expect(q(el, ".nx-extension-result").getAttribute("data-status")).toBe("failed");
    expect(q(el, ".nx-extension-result__title").textContent.trim()).toBe("Własny tytuł");
    expect(el.querySelector("[aria-label='Zamknij panel wyniku']")).toBeNull();
  });

  it("zmiana adresu otwiera nowy strumień, a odłączenie go zamyka", async () => {
    const fake = fakeFactory();
    const el = await mountElement<NxExtensionResult>(
      "nx-extension-result",
      { sourceFactory: fake.factory },
      { "events-url": "https://agent.danaco-nexus.pl/e1" },
    );
    el.eventsUrl = "https://agent.danaco-nexus.pl/e2";
    await update(el);
    expect(fake.factory().close).toHaveBeenCalledTimes(1);
    el.remove();
    expect(fake.factory().close).toHaveBeenCalledTimes(2);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
