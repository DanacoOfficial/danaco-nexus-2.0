// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/main.test.tsx
// Responsibility:   Implements main.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment jsdom
import { act } from "react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

class FakeWebSocket {
  static instances: FakeWebSocket[] = [];
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;
  closedWith: number | undefined;

  constructor(readonly url: string) {
    FakeWebSocket.instances.push(this);
  }

  send(): void {}

  close(code?: number): void {
    this.closedWith = code;
  }
}

beforeEach(() => {
  FakeWebSocket.instances = [];
  vi.stubGlobal("WebSocket", FakeWebSocket);
  vi.stubGlobal("fetch", () => Promise.resolve(new Response("{}", { status: 503 })));
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  document.body.innerHTML = '<div id="root"></div>';
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

it("main montuje aplikację w #root i łączy z brokerem WebSocket", async () => {
  await act(async () => {
    await import("../src/main.tsx");
  });
  expect(document.querySelector(".inbox-panel-title")?.textContent).toBe("Czat");
  expect(document.querySelector(".connection-banner")?.textContent).toBe("Łączenie z czatem…");
  expect(FakeWebSocket.instances[0]?.url).toMatch(/\/api\/chat\/v1\/ws$/);
});

it("zamyka połączenie przy odmontowaniu", async () => {
  const { createRoot } = await import("react-dom/client");
  const { Root } = await import("../src/root.tsx");
  const root = createRoot(document.getElementById("root") as HTMLElement);
  await act(async () => root.render(<Root />));
  await act(async () => root.unmount());
  expect(FakeWebSocket.instances[0]?.closedWith).toBe(1000);
});

it("main zgłasza brak elementu #root", async () => {
  document.body.innerHTML = "";
  await expect(import("../src/main.tsx")).rejects.toThrow("#root");
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
