// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/extensions.test.ts
// Responsibility:   Implements extensions.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  appIdFromContext,
  invokeExtension,
  premiumTarget,
  resetTabState,
  sendFunnelEvent,
  tabSession,
} from "../src/core/extensions.ts";
import { PROBLEM_EVENT } from "../src/core/problems.ts";
import type { ExtensionDeclaration } from "../src/core/types.ts";
import { freeContext, jsonResponse, premiumContext } from "./support/fixtures.ts";

const declaration: ExtensionDeclaration = {
  id: "mail.message.actions",
  app: "mail",
  place: { surface: "web", view: "message", anchor: "toolbar", placement: "toolbar" },
  free_behavior: "teaser",
};

beforeEach(() => {
  resetTabState();
});
afterEach(() => {
  vi.restoreAllMocks();
});

describe("lejek zaślepki", () => {
  it("wysyła viewed raz na kartę i punkt, activated za każdym razem", async () => {
    const fetchMock = vi.fn(() => Promise.resolve(jsonResponse({}, 204)));
    const options = { fetch: fetchMock as unknown as typeof fetch };
    await sendFunnelEvent("mail", declaration, "viewed", options);
    await sendFunnelEvent("mail", declaration, "viewed", options);
    await sendFunnelEvent("mail", declaration, "activated", options);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/mail/v1/premium-extension-events");
    expect(init.credentials).toBe("include");
    expect(init.headers).toMatchObject({ "X-Nexus-Request": "1" });
    expect(JSON.parse(init.body as string)).toEqual({
      extension_id: "mail.message.actions",
      kind: "viewed",
      surface: "web",
      session_id: tabSession(),
    });
  });

  it("błąd sieci nie przerywa i nie zgłasza wyjątku", async () => {
    const fetchMock = vi.fn(() => Promise.reject(new TypeError("sieć")));
    await expect(
      sendFunnelEvent("mail", declaration, "activated", {
        fetch: fetchMock as unknown as typeof fetch,
      }),
    ).resolves.toBeUndefined();
  });

  it("adres oferty dostaje parametr from z identyfikatorem punktu", () => {
    expect(premiumTarget(freeContext(), "mail.message.actions")).toBe(
      "https://home.danaco-nexus.pl/premium?from=mail.message.actions",
    );
    expect(premiumTarget(null, "x")).toBeNull();
    expect(appIdFromContext(freeContext())).toBe("mail");
    expect(appIdFromContext(null)).toBeNull();
  });
});

describe("invokeExtension", () => {
  const resource = { app: "mail", type: "message", id: "m-1" };

  it("wysyła jedno POST na adres usługi z kluczem idempotencji i nagłówkiem CSRF", async () => {
    const context = premiumContext();
    const fetchMock = vi.fn(() =>
      Promise.resolve(
        jsonResponse(
          { run_id: "r1", events_url: "/api/agent/v1/runs/r1/events", presentation: "panel" },
          202,
        ),
      ),
    );
    const entry = context.extensions[0];
    if (entry === undefined) throw new Error("brak wpisu");
    const result = await invokeExtension(
      { entry, context, resource },
      { fetch: fetchMock as unknown as typeof fetch },
    );
    expect(result).toEqual({
      kind: "accepted",
      eventsUrl: "https://agent.danaco-nexus.pl/api/agent/v1/runs/r1/events",
      presentation: "panel",
    });
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("https://agent.danaco-nexus.pl/api/agent/v1/actions");
    expect(init.credentials).toBe("include");
    const headers = init.headers as Record<string, string>;
    expect(headers["Idempotency-Key"]).toMatch(/^[0-9a-f-]{36}$/u);
    expect(headers["X-Nexus-Request"]).toBe("1");
    expect(JSON.parse(init.body as string)).toEqual({
      extension_id: "agent.mail.summarize",
      context: { app: "mail", type: "message", data: { id: "m-1" } },
      input: null,
    });
  });

  it("konto Free nie wysyła żądania do usługi Premium, także z błędnym wpisem extensions", async () => {
    const fetchMock = vi.fn();
    const wrong = {
      ...freeContext(),
      services: ["agent"],
      extensions: premiumContext().extensions,
    };
    const entry = wrong.extensions[0];
    if (entry === undefined) throw new Error("brak wpisu");
    const result = await invokeExtension(
      { entry, context: wrong, resource },
      { fetch: fetchMock as unknown as typeof fetch },
    );
    expect(result).toEqual({ kind: "error" });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("odpowiedź 402 trafia do reportProblem, a błąd sieci daje error", async () => {
    const context = premiumContext();
    const entry = context.extensions[0];
    if (entry === undefined) throw new Error("brak wpisu");
    const listener = vi.fn();
    window.addEventListener(PROBLEM_EVENT, listener);
    const problem = vi.fn(() =>
      Promise.resolve(jsonResponse({ type: "premium-required", reason: "plan_without_ai" }, 402)),
    );
    expect(
      await invokeExtension(
        { entry, context, resource },
        { fetch: problem as unknown as typeof fetch },
      ),
    ).toEqual({ kind: "problem" });
    expect(listener).toHaveBeenCalledTimes(1);
    window.removeEventListener(PROBLEM_EVENT, listener);
    const broken = vi.fn(() => Promise.reject(new TypeError("sieć")));
    expect(
      await invokeExtension(
        { entry, context, resource },
        { fetch: broken as unknown as typeof fetch },
      ),
    ).toEqual({ kind: "error" });
    const html = vi.fn(() => Promise.resolve(new Response("x", { status: 500 })));
    expect(
      await invokeExtension(
        { entry, context, resource },
        { fetch: html as unknown as typeof fetch },
      ),
    ).toEqual({ kind: "error" });
  });

  it("odrzuca adres działania spoza pochodzenia usługi i events_url spoza niego", async () => {
    const context = premiumContext();
    const entry = context.extensions[0];
    if (entry === undefined) throw new Error("brak wpisu");
    const fetchMock = vi.fn();
    const foreign = { ...entry, action: { ...entry.action, path: "https://obce.example/api" } };
    expect(
      await invokeExtension(
        { entry: foreign, context, resource },
        { fetch: fetchMock as unknown as typeof fetch },
      ),
    ).toEqual({ kind: "error" });
    expect(fetchMock).not.toHaveBeenCalled();
    const accepted = vi.fn(() =>
      Promise.resolve(jsonResponse({ events_url: "https://obce.example/e" }, 202)),
    );
    const result = await invokeExtension(
      { entry, context, resource },
      { fetch: accepted as unknown as typeof fetch },
    );
    expect(result).toEqual({ kind: "accepted", eventsUrl: null, presentation: null });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
