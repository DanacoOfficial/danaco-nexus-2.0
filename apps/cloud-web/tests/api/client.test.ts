// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/tests/api/client.test.ts
// Responsibility:   Implements client.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it, vi } from "vitest";
import { CHUNK_SIZE, CloudApi, SINGLE_UPLOAD_LIMIT, type Fetcher } from "../../src/api/client.ts";
import { ApiError, messageOf } from "../../src/api/problem.ts";

interface Call {
  url: string;
  init: RequestInit;
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function recorder(responses: Response[]): { fetcher: Fetcher; calls: Call[] } {
  const calls: Call[] = [];
  const fetcher: Fetcher = (url, init = {}) => {
    calls.push({ url, init });
    const next = responses.shift();
    return Promise.resolve(next ?? new Response(null, { status: 204 }));
  };
  return { fetcher, calls };
}

describe("CloudApi", () => {
  it("wywołuje listę folderu z prefiksem API, ścieżką i ciasteczkiem sesji", async () => {
    const { fetcher, calls } = recorder([json({ items: [], next_cursor: null })]);
    const page = await new CloudApi(fetcher).listFolder("/Dokumenty");
    expect(page.items).toEqual([]);
    expect(calls[0]?.url).toBe("/api/cloud/v1/files?path=%2FDokumenty&limit=200");
    expect(calls[0]?.init.credentials).toBe("same-origin");
  });

  it("zamienia odpowiedź problemu RFC 9457 na ApiError z opisem", async () => {
    const problem = { type: "https://errors.danaco-nexus.pl/plan-limit-exceeded", title: "Limit", detail: "Przestrzeń konta jest pełna." };
    const { fetcher } = recorder([json(problem, 409)]);
    const error = await new CloudApi(fetcher).createFolder("/A").catch((failure: unknown) => failure);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).problem.code).toBe("plan-limit-exceeded");
    expect(messageOf(error)).toBe("Przestrzeń konta jest pełna.");
  });

  it("podaje opis zastępczy, gdy odpowiedź błędu nie jest JSON", async () => {
    const { fetcher } = recorder([new Response("<html>", { status: 503 })]);
    const error = await new CloudApi(fetcher).quota().catch((failure: unknown) => failure);
    expect(messageOf(error)).toMatch(/chwilowo niedostępna/);
  });

  it("wywołuje obsługę wygaśnięcia sesji przy 401", async () => {
    const onUnauthorized = vi.fn();
    const { fetcher } = recorder([json({ detail: "Brak sesji." }, 401)]);
    await expect(new CloudApi(fetcher, onUnauthorized).quota()).rejects.toThrow("Brak sesji.");
    expect(onUnauthorized).toHaveBeenCalledOnce();
  });

  it("zapisuje mały plik jednym żądaniem PUT", async () => {
    const written = { file_id: 7, path: "/a.txt", etag: "e", size_bytes: 3 };
    const { fetcher, calls } = recorder([json(written, 201)]);
    const progress = vi.fn();
    expect(await new CloudApi(fetcher).upload("/a.txt", new Blob(["abc"]), progress)).toEqual(written);
    expect(calls[0]?.url).toBe("/api/cloud/v1/files/content?path=%2Fa.txt");
    expect(calls[0]?.init.method).toBe("PUT");
    expect(progress).toHaveBeenCalledWith(3);
  });

  it("przesyła duży plik kawałkami i kończy sesję", async () => {
    const size = SINGLE_UPLOAD_LIMIT + 1;
    const big = { size, slice: (start: number, end: number) => new Blob([new Uint8Array(end - start)]) } as unknown as Blob;
    const count = Math.ceil(size / CHUNK_SIZE);
    const session = { upload_id: "u-1", path: "/big", size_bytes: size, chunk_size: CHUNK_SIZE, chunk_count: count, received: [], expires_at: "" };
    const chunkResponses = Array.from({ length: count }, () => new Response(null, { status: 204 }));
    const { fetcher, calls } = recorder([json(session, 201), ...chunkResponses, json({ file_id: 1, path: "/big", etag: "e", size_bytes: size }, 201)]);
    const progress = vi.fn();
    await new CloudApi(fetcher).upload("/big", big, progress);
    expect(calls[1]?.url).toBe("/api/cloud/v1/uploads/u-1/chunks/1");
    expect(calls.at(-1)?.url).toBe("/api/cloud/v1/uploads/u-1/complete");
    expect(progress).toHaveBeenLastCalledWith(size);
  });

  it("anuluje sesję przesyłania po błędzie kawałka", async () => {
    const size = SINGLE_UPLOAD_LIMIT + 1;
    const big = { size, slice: () => new Blob(["x"]) } as unknown as Blob;
    const session = { upload_id: "u-2", path: "/big", size_bytes: size, chunk_size: CHUNK_SIZE, chunk_count: 11, received: [], expires_at: "" };
    const { fetcher, calls } = recorder([json(session, 201), json({ detail: "Skaner niedostępny." }, 503)]);
    await expect(new CloudApi(fetcher).upload("/big", big)).rejects.toThrow("Skaner niedostępny.");
    expect(calls.at(-1)?.url).toBe("/api/cloud/v1/uploads/u-2");
    expect(calls.at(-1)?.init.method).toBe("DELETE");
  });

  it("buduje adresy pobrania, miniatury i operacji kosza", async () => {
    const { fetcher, calls } = recorder([json({ item_id: "t 1", original_path: "/a" })]);
    const api = new CloudApi(fetcher);
    expect(api.contentUrl("/a b.pdf", true)).toBe("/api/cloud/v1/files/content?path=%2Fa+b.pdf&inline=true");
    expect(api.thumbnailUrl(5)).toBe("/api/cloud/v1/files/thumbnail?file_id=5&size=128");
    await api.restore("t 1");
    expect(calls[0]?.url).toBe("/api/cloud/v1/trash/t%201/restore");
  });

  it("tworzy link udostępnienia typu link", async () => {
    const { fetcher, calls } = recorder([json({ share_id: "1" }, 201)]);
    await new CloudApi(fetcher).createShare({ path: "/a", permission: "read" });
    expect(JSON.parse(String(calls[0]?.init.body))).toEqual({ type: "link", path: "/a", permission: "read" });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
