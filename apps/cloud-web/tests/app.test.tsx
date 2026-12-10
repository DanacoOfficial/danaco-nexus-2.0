// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/tests/app.test.tsx
// Responsibility:   Implements app.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { ToastProvider } from "@nexus/design-react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { CloudApi, type Fetcher } from "../src/api/client.ts";
import { App } from "../src/app.tsx";

const FOLDER = {
  file_id: 2,
  path: "/Dokumenty",
  name: "Dokumenty",
  type: "folder",
  mime: "httpd/unix-directory",
  size_bytes: 0,
  etag: "a",
  modified_at: "2026-01-02T10:00:00Z",
  favorite: false,
};
const FILE = { ...FOLDER, file_id: 3, path: "/raport.pdf", name: "raport.pdf", type: "file", mime: "application/pdf", size_bytes: 2048 };

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function route(url: string): Response {
  if (url.startsWith("/api/cloud/v1/files?path=%2F&")) return json({ items: [FILE, FOLDER], next_cursor: null });
  if (url.startsWith("/api/cloud/v1/files?path=%2FDokumenty")) return json({ items: [], next_cursor: null });
  if (url === "/api/cloud/v1/quota") {
    return json({ allowance_bytes: null, used_bytes: 2048, available_bytes: null, used_by_source: { files: 2048 }, measured_at: "" });
  }
  if (url.startsWith("/api/cloud/v1/trash")) return json({ items: [], next_cursor: null });
  if (url === "/api/cloud/v1/sync-info") {
    return json({ server_url: "https://cloud.example", webdav_url: "https://cloud.example/remote.php/dav/files/u/", uid: "u", qr_payload: "", apps: { android: "https://example/a" } });
  }
  return json({ detail: "Nie znaleziono." }, 404);
}

let root: Root;
let calls: string[];

async function render(): Promise<void> {
  const fetcher: Fetcher = (url) => {
    calls.push(url);
    return Promise.resolve(route(url));
  };
  root = createRoot(document.getElementById("root") as HTMLElement);
  await act(async () => {
    root.render(
      <ToastProvider>
        <App api={new CloudApi(fetcher)} />
      </ToastProvider>,
    );
  });
}

async function goTo(hash: string): Promise<void> {
  await act(async () => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
}

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  document.body.innerHTML = '<div id="root"></div>';
  window.location.hash = "";
  calls = [];
});

afterEach(async () => {
  await act(async () => root.unmount());
  vi.unstubAllGlobals();
});

it("pokazuje folder przed plikiem, rozmiar i zajęte miejsce", async () => {
  await render();
  const names = [...document.querySelectorAll(".file-table-name")].map((node) => node.textContent);
  expect(names).toEqual(["Dokumenty", "raport.pdf"]);
  expect(document.body.textContent).toContain("2 KB");
  expect(document.querySelector(".quota-meter-summary")?.textContent).toBe("Zajęte: 2 KB");
  const link = document.querySelector<HTMLAnchorElement>("a.file-table-name");
  expect(link?.getAttribute("href")).toBe("/api/cloud/v1/files/content?path=%2Fraport.pdf&inline=true");
});

it("otwiera folder i pokazuje pusty stan", async () => {
  await render();
  await act(async () => {
    document.querySelector<HTMLButtonElement>("button.file-table-name")?.click();
  });
  await goTo(window.location.hash);
  expect(calls.some((url) => url.startsWith("/api/cloud/v1/files?path=%2FDokumenty"))).toBe(true);
  expect(document.body.textContent).toContain("Folder jest pusty");
  expect(document.querySelector("[aria-current=page].path-bar-current")?.textContent).toBe("Dokumenty");
});

it("przełącza widoki kosza i synchronizacji", async () => {
  await render();
  await goTo("#/trash");
  expect(document.querySelector("h1")?.textContent).toBe("Kosz");
  expect(document.body.textContent).toContain("Kosz jest pusty");
  await goTo("#/sync");
  expect(document.querySelector("h1")?.textContent).toBe("Synchronizacja");
  expect(document.body.textContent).toContain("https://cloud.example/remote.php/dav/files/u/");
  expect(document.body.textContent).toContain("Aplikacja na Androida");
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
