// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/react-extensions.test.tsx
// Responsibility:   Implements react-extensions.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act } from "react";
import {
  publishShell,
  type ExtensionDeclaration,
  type Placement,
  type ShellContext,
} from "../src/core/index.ts";
import { resetTabState } from "../src/core/extensions.ts";
import { ExtensionResultPanel, ExtensionSlot } from "../src/react/index.ts";
import { freeContext, jsonResponse, premiumContext } from "./support/fixtures.ts";
import { click, mount, q, qa } from "../../design-react/tests/support/dom.tsx";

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
  return (
    <ExtensionSlot
      point="mail.message.actions"
      placement={placement}
      contextType="message"
      contextId="m-1"
      context={context}
      declaration={declaration(placement, behavior)}
      teaserLabel="Podsumuj wiadomość"
    />
  );
}

describe("ExtensionSlot: brak węzła", () => {
  it.each(PLACEMENTS)("Free + hidden, placement %s: kontener nie ma potomków", (placement) => {
    const mounted = mount(slot(freeContext(), placement));
    expect(mounted.container.childElementCount).toBe(0);
  });

  it("konto Free z błędnym wpisem extensions nadal nie ma węzła ani żądań", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const wrong = {
      ...freeContext(),
      services: ["agent"],
      extensions: premiumContext().extensions,
    };
    const mounted = mount(slot(wrong, "toolbar"));
    expect(mounted.container.childElementCount).toBe(0);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("ExtensionSlot: zaślepka", () => {
  it("Free + teaser: przycisk z odznaką, jedno viewed na kartę i activated po kliknięciu z from", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse({}, 204)));
    vi.stubGlobal("fetch", fetchMock);
    const mounted = mount(slot(freeContext(), "toolbar", "teaser"));
    const button = q("[data-testid=trigger]");
    expect(button.textContent).toContain("Podsumuj wiadomość");
    expect(button.textContent).toContain("Premium");
    mounted.rerender(slot(freeContext(), "toolbar", "teaser"));
    mount(slot(freeContext(), "toolbar", "teaser"));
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
    expect(
      fetchMock.mock.calls.every((call) => call[0] === "/api/mail/v1/premium-extension-events"),
    ).toBe(true);
  });
});

describe("ExtensionSlot: tryb aktywny", () => {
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

  it.each(PLACEMENTS)("placement %s rysuje działanie z kontekstu", (placement) => {
    mount(slot(PREMIUM, placement));
    expect(q(`.nx-extension-slot[data-placement=${placement}]`).textContent).toContain("Podsumuj");
  });

  it("dashboard_card ma nagłówek Agent Nexus, a context_menu etykietę grupy", () => {
    mount(slot(PREMIUM, "dashboard_card"));
    expect(q(".nx-extension-slot__title").textContent).toBe("Agent Nexus");
    mount(slot(PREMIUM, "context_menu"));
    expect(q("[role=group]").getAttribute("aria-label")).toBe("Nexus Premium");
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
    const seen = vi.fn();
    document.addEventListener("nexus-extension-invoke", seen);
    mount(slot(PREMIUM, "toolbar"));
    click(q(".nx-extension-slot button"));
    await vi.waitFor(() => {
      expect(q(".nx-extension-result")).toBeTruthy();
    });
    expect(seen).toHaveBeenCalledTimes(1);
    expect((seen.mock.calls[0]?.[0] as CustomEvent).detail).toEqual({
      extensionId: "agent.mail.summarize",
      point: "mail.message.actions",
      context: { app: "mail", type: "message", id: "m-1" },
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0]?.[0]).toBe("https://agent.danaco-nexus.pl/api/agent/v1/actions");
    click(q("[aria-label='Zamknij panel wyniku']"));
    expect(document.querySelector(".nx-extension-result")).toBeNull();
    document.removeEventListener("nexus-extension-invoke", seen);
  });

  it("anulowane zdarzenie nie wysyła żądania", () => {
    const fetchMock = stubAgentFetch();
    const cancel = (event: Event): void => {
      event.preventDefault();
    };
    document.addEventListener("nexus-extension-invoke", cancel);
    mount(slot(PREMIUM, "empty_state"));
    click(q(".nx-extension-slot button"));
    expect(fetchMock).not.toHaveBeenCalled();
    document.removeEventListener("nexus-extension-invoke", cancel);
  });

  it("błąd sieci pokazuje panel z komunikatem o niepowodzeniu", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.reject(new TypeError("sieć"))),
    );
    mount(slot(PREMIUM, "toolbar"));
    click(q(".nx-extension-slot button"));
    await vi.waitFor(() => {
      expect(q(".nx-extension-result__text").textContent).toBe(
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
    mount(slot(PREMIUM, "toolbar"));
    click(q(".nx-extension-slot button"));
    await vi.waitFor(() => {
      expect(listener).toHaveBeenCalledTimes(1);
    });
    expect(document.querySelector(".nx-extension-result")).toBeNull();
    window.removeEventListener("nexus-problem", listener);
  });

  it("nadmiar działań w toolbar trafia do menu Więcej", () => {
    const context = premiumContext();
    const base = context.extensions[0];
    if (base === undefined) throw new Error("brak wpisu");
    context.extensions = ["a", "b", "c", "d", "e"].map((id) => ({
      ...base,
      id: `agent.${id}`,
      label: `Działanie ${id}`,
    }));
    mount(slot(context, "toolbar"));
    expect(qa(".nx-extension-slot button").map((node) => node.textContent)).toEqual([
      "Działanie a",
      "Działanie b",
      "Działanie c",
      "Więcej",
    ]);
    click(q(".nx-extension-slot .nx-menu button, .nx-extension-slot [aria-haspopup=menu]"));
    expect(qa("[role=menuitem]").map((node) => node.textContent)).toEqual([
      "Działanie d",
      "Działanie e",
    ]);
  });

  it("korzysta z kontekstu opublikowanego przez powłokę, gdy nie podano własnego", () => {
    publishShell({ currentApp: "mail", context: PREMIUM });
    mount(
      <ExtensionSlot
        point="mail.message.actions"
        placement="toolbar"
        contextType="message"
        contextId="m-1"
      />,
    );
    expect(q(".nx-extension-slot").textContent).toContain("Podsumuj");
    act(() => {
      publishShell({ currentApp: "mail", context: freeContext() });
    });
    expect(document.querySelector(".nx-extension-slot")).toBeNull();
  });
});

describe("ExtensionResultPanel", () => {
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
      emit: (type: string, data: string) => {
        act(() => {
          handlers.get(type)?.({ data } as MessageEvent<string>);
        });
      },
      source,
    };
  }

  it("pokazuje postęp, tekst ze strumienia i zakończenie", () => {
    const fake = fakeFactory();
    mount(
      <ExtensionResultPanel
        eventsUrl="https://agent.danaco-nexus.pl/e"
        sourceFactory={fake.factory}
      />,
    );
    expect(q(".nx-extension-result").getAttribute("aria-label")).toBe("Wynik działania");
    expect(q(".nx-extension-result__text").textContent).toContain("Agent pracuje nad wynikiem");
    fake.emit("delta", JSON.stringify({ text: "Streszczenie" }));
    expect(qa(".nx-extension-result__text").at(-1)?.textContent).toBe("Streszczenie");
    fake.emit("done", "");
    expect(q(".nx-extension-result").getAttribute("data-status")).toBe("done");
  });

  it("brak adresu strumienia daje stan niepowodzenia", () => {
    mount(<ExtensionResultPanel eventsUrl={null} title="Własny tytuł" />);
    expect(q(".nx-extension-result").getAttribute("data-status")).toBe("failed");
    expect(q(".nx-extension-result__title").textContent).toBe("Własny tytuł");
    expect(document.querySelector("[aria-label='Zamknij panel wyniku']")).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
