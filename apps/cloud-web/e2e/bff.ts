// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/e2e/bff.ts
// Responsibility:   Implements bff.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import type { Page, Request, Route } from "@playwright/test";

type Json = Record<string, unknown>;

interface Item {
  file_id: number;
  path: string;
  name: string;
  type: "file" | "folder";
  mime: string;
  size_bytes: number;
  etag: string;
  modified_at: string;
  favorite: boolean;
}

const MODIFIED = "2026-11-30T09:15:00Z";
const CONTEXT_FILE = new URL("../../../contracts/fixtures/design/shell-context/valid/free.json", import.meta.url);

/** Funkcja zwraca kontekst powłoki z pliku wzorcowego kontraktu przeniesiony do aplikacji `cloud`. */
function shellContext(): Json {
  const base = JSON.parse(readFileSync(CONTEXT_FILE, "utf8")) as Json;
  const links = Object.entries(base["links"] as Json).map(([key, value]) => [
    key,
    typeof value === "string" ? value.replaceAll("/calendar/", "/cloud/").replace("from=calendar", "from=cloud") : value,
  ]);
  return { ...base, links: Object.fromEntries(links) };
}

function parentOf(path: string): string {
  const index = path.lastIndexOf("/");
  return index <= 0 ? "/" : path.slice(0, index);
}

/** Klasa przechowuje stan dysku mocka BFF Nexus Cloud dla jednego testu. */
export class CloudState {
  items: Item[] = [];
  trash: { item_id: string; item: Item; deleted_at: string }[] = [];
  shares: Json[] = [];
  requests: string[] = [];
  #next = 10;

  constructor() {
    this.add("/Dokumenty", "folder", 0);
    this.add("/Zdjęcia", "folder", 0);
    this.add("/raport roczny.pdf", "file", 245_760, "application/pdf");
  }

  add(path: string, type: "file" | "folder", size: number, mime = "application/octet-stream"): Item {
    this.#next += 1;
    const name = path.slice(path.lastIndexOf("/") + 1);
    const item = { file_id: this.#next, path, name, type, mime: type === "folder" ? "httpd/unix-directory" : mime, size_bytes: size, etag: `e${this.#next}`, modified_at: MODIFIED, favorite: false };
    this.items.push(item);
    return item;
  }

  usedBytes(): number {
    return [...this.items, ...this.trash.map((entry) => entry.item)].reduce((sum, item) => sum + item.size_bytes, 0);
  }
}

function json(route: Route, body: unknown, status = 200): Promise<void> {
  return route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
}

function problem(route: Route, status: number, detail: string): Promise<void> {
  return route.fulfill({ status, contentType: "application/problem+json", body: JSON.stringify({ type: "about:blank", title: "Błąd", status, detail }) });
}

function body(request: Request): Json {
  return (request.postDataJSON() ?? {}) as Json;
}

type Handler = (state: CloudState, route: Route, url: URL, request: Request) => Promise<void>;

const listFiles: Handler = (state, route, url) => {
  const folder = url.searchParams.get("path") ?? "/";
  return json(route, { items: state.items.filter((item) => parentOf(item.path) === folder), next_cursor: null });
};

const createFolder: Handler = (state, route, _url, request) => {
  const path = String(body(request)["path"]);
  if (state.items.some((item) => item.path === path)) return problem(route, 409, "Element o tej nazwie już istnieje.");
  return json(route, state.add(path, "folder", 0), 201);
};

const putContent: Handler = (state, route, url, request) => {
  const path = url.searchParams.get("path") ?? "/bez-nazwy";
  const item = state.add(path, "file", request.postDataBuffer()?.length ?? 0, "text/plain");
  return json(route, { file_id: item.file_id, path, etag: item.etag, size_bytes: item.size_bytes }, 201);
};

const moveFile: Handler = (state, route, _url, request) => {
  const change = body(request);
  const item = state.items.find((entry) => entry.path === change["path"]);
  if (item === undefined) return problem(route, 404, "Nie znaleziono elementu.");
  item.path = String(change["new_path"]);
  item.name = item.path.slice(item.path.lastIndexOf("/") + 1);
  return json(route, item);
};

const deleteFiles: Handler = (state, route, _url, request) => {
  const paths = body(request)["paths"] as string[];
  for (const item of state.items.filter((entry) => paths.includes(entry.path))) {
    state.items = state.items.filter((entry) => entry !== item);
    state.trash.push({ item_id: `t${item.file_id}`, item, deleted_at: MODIFIED });
  }
  return json(route, { deleted: paths });
};

const FILE_ROUTES: Readonly<Record<string, Handler>> = {
  "GET /files": listFiles,
  "POST /folders": createFolder,
  "PUT /files/content": putContent,
  "PATCH /files": moveFile,
  "POST /files/delete": deleteFiles,
};

function handleFiles(state: CloudState, route: Route, url: URL, request: Request): Promise<void> | undefined {
  const handler = FILE_ROUTES[`${request.method()} ${url.pathname.replace("/api/cloud/v1", "")}`];
  return handler?.(state, route, url, request);
}

function handleTrash(state: CloudState, route: Route, url: URL, request: Request): Promise<void> | undefined {
  const method = request.method();
  if (url.pathname.endsWith("/trash") && method === "GET") {
    const items = state.trash.map(({ item_id, item, deleted_at }) => ({ item_id, name: item.name, original_path: item.path, type: item.type, size_bytes: item.size_bytes, deleted_at }));
    return json(route, { items, next_cursor: null });
  }
  const restore = /\/trash\/([^/]+)\/restore$/.exec(url.pathname);
  if (restore !== null && method === "POST") {
    const entry = state.trash.find((candidate) => candidate.item_id === restore[1]);
    if (entry === undefined) return problem(route, 404, "Nie ma takiego elementu w koszu.");
    state.trash = state.trash.filter((candidate) => candidate !== entry);
    state.items.push(entry.item);
    return json(route, { item_id: entry.item_id, original_path: entry.item.path });
  }
  if (url.pathname.endsWith("/trash") && method === "DELETE") {
    state.trash = [];
    return route.fulfill({ status: 204 });
  }
  return undefined;
}

function handleShares(state: CloudState, route: Route, url: URL, request: Request): Promise<void> | undefined {
  if (!url.pathname.endsWith("/shares")) return undefined;
  if (request.method() === "GET") {
    return json(route, state.shares.filter((share) => share["path"] === url.searchParams.get("path")));
  }
  const draft = body(request);
  const share = { share_id: String(state.shares.length + 1), type: "link", path: draft["path"], file_id: 1, permission: draft["permission"], url: `https://cloud.danaco-nexus.pl/s/abc${state.shares.length + 1}`, expires_on: draft["expires_on"] ?? null, has_password: draft["password"] !== undefined, label: "" };
  state.shares.push(share);
  return json(route, share, 201);
}

function handleAccount(state: CloudState, route: Route, url: URL): Promise<void> | undefined {
  if (url.pathname.endsWith("/shell/context")) return json(route, shellContext());
  if (url.pathname.endsWith("/quota")) {
    const used = state.usedBytes();
    return json(route, { allowance_bytes: 5 * 1024 ** 3, used_bytes: used, available_bytes: 5 * 1024 ** 3 - used, used_by_source: { files: used }, measured_at: MODIFIED });
  }
  if (url.pathname.endsWith("/sync-info")) {
    const server = "https://cloud.danaco-nexus.pl";
    return json(route, { server_url: server, webdav_url: `${server}/remote.php/dav/files/jan/`, uid: "jan", qr_payload: `nc://login/server:${server}`, apps: { desktop: "https://nextcloud.com/install/#install-clients", android: "https://play.google.com/store/apps/details?id=com.nextcloud.client" } });
  }
  return undefined;
}

/** Funkcja kieruje trasy `/api/cloud/v1/*` strony do mocka BFF ze stanem `state`. */
export async function mockCloud(page: Page, state = new CloudState()): Promise<CloudState> {
  await page.route("**/api/cloud/v1/**", (route) => {
    const request = route.request();
    const url = new URL(request.url());
    state.requests.push(`${request.method()} ${url.pathname}`);
    const handled =
      handleFiles(state, route, url, request) ??
      handleTrash(state, route, url, request) ??
      handleShares(state, route, url, request) ??
      handleAccount(state, route, url);
    return handled ?? problem(route, 404, "Nie znaleziono trasy.");
  });
  return state;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
