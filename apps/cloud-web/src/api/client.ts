// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/api/client.ts
// Responsibility:   Implements client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { API_PREFIX } from "../api-prefix.ts";
import { ApiError, readProblem } from "./problem.ts";
import type {
  FilePage,
  Quota,
  ShareDraft,
  ShareItem,
  SyncInfo,
  TrashPage,
  UploadState,
  Written,
} from "./types.ts";

/** Stała wyznacza największy plik zapisywany jednym żądaniem; większy plik klient przesyła kawałkami. */
export const SINGLE_UPLOAD_LIMIT = 100 * 1024 * 1024;

/** Przesyłanie kawałkami dzieli plik na kawałki tej wielkości. */
export const CHUNK_SIZE = 10 * 1024 * 1024;

/** Typ opisuje funkcję wysyłającą żądanie HTTP (domyślnie `fetch`). */
export type Fetcher = (input: string, init?: RequestInit) => Promise<Response>;

/** Typ opisuje funkcję zgłaszającą postęp przesyłania w bajtach. */
export type ProgressListener = (sentBytes: number) => void;

function query(params: Record<string, string | number | boolean | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) search.set(key, String(value));
  }
  const text = search.toString();
  return text === "" ? "" : `?${text}`;
}

const JSON_HEADERS = { "Content-Type": "application/json" };

/** Klasa wywołuje trasy `/api/cloud/v1` z ciasteczkiem sesji BFF tego samego pochodzenia. */
export class CloudApi {
  readonly #fetch: Fetcher;
  readonly #onUnauthorized: () => void;

  constructor(fetcher: Fetcher, onUnauthorized: () => void = () => undefined) {
    this.#fetch = fetcher;
    this.#onUnauthorized = onUnauthorized;
  }

  async #send(path: string, init: RequestInit = {}): Promise<Response> {
    const response = await this.#fetch(`${API_PREFIX}${path}`, {
      credentials: "same-origin",
      ...init,
      headers: { Accept: "application/json", ...init.headers },
    });
    if (response.ok) return response;
    if (response.status === 401) this.#onUnauthorized();
    throw new ApiError(await readProblem(response));
  }

  async #json<T>(path: string, init: RequestInit = {}): Promise<T> {
    return (await (await this.#send(path, init)).json()) as T;
  }

  listFolder(path: string, cursor?: string): Promise<FilePage> {
    return this.#json(`/files${query({ path, cursor, limit: 200 })}`);
  }

  createFolder(path: string): Promise<unknown> {
    return this.#json("/folders", { method: "POST", headers: JSON_HEADERS, body: JSON.stringify({ path }) });
  }

  move(path: string, newPath: string): Promise<unknown> {
    return this.#json("/files", {
      method: "PATCH",
      headers: JSON_HEADERS,
      body: JSON.stringify({ path, new_path: newPath }),
    });
  }

  remove(paths: readonly string[]): Promise<{ deleted: string[] }> {
    return this.#json("/files/delete", {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ paths }),
    });
  }

  /** Metoda zwraca adres pobrania pliku; `inline` otwiera podgląd typów bezpiecznych w przeglądarce. */
  contentUrl(path: string, inline = false): string {
    return `${API_PREFIX}/files/content${query({ path, inline: inline || undefined })}`;
  }

  thumbnailUrl(fileId: number, size = 128): string {
    return `${API_PREFIX}/files/thumbnail${query({ file_id: fileId, size })}`;
  }

  /** Metoda pobiera archiwum ZIP wskazanych ścieżek jako obiekt Blob. */
  async archive(paths: readonly string[]): Promise<Blob> {
    const response = await this.#send("/files/archive", {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ paths }),
    });
    return response.blob();
  }

  /** Metoda zapisuje plik pod ścieżką, a plik większy niż `SINGLE_UPLOAD_LIMIT` przesyła kawałkami. */
  async upload(path: string, file: Blob, onProgress: ProgressListener = () => undefined): Promise<Written> {
    if (file.size <= SINGLE_UPLOAD_LIMIT) {
      const written = await this.#json<Written>(`/files/content${query({ path })}`, {
        method: "PUT",
        headers: { "Content-Type": "application/octet-stream" },
        body: file,
      });
      onProgress(file.size);
      return written;
    }
    return this.#uploadChunked(path, file, onProgress);
  }

  async #uploadChunked(path: string, file: Blob, onProgress: ProgressListener): Promise<Written> {
    const session = await this.#json<UploadState>("/uploads", {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ path, size: file.size, chunk_size: CHUNK_SIZE }),
    });
    const base = `/uploads/${encodeURIComponent(session.upload_id)}`;
    try {
      let sent = 0;
      for (let number = 1; number <= session.chunk_count; number += 1) {
        const start = (number - 1) * session.chunk_size;
        const chunk = file.slice(start, Math.min(start + session.chunk_size, file.size));
        await this.#send(`${base}/chunks/${number}`, {
          method: "PUT",
          headers: { "Content-Type": "application/octet-stream" },
          body: chunk,
        });
        sent += chunk.size;
        onProgress(sent);
      }
      return await this.#json<Written>(`${base}/complete`, {
        method: "POST",
        headers: JSON_HEADERS,
        body: JSON.stringify({ size: file.size }),
      });
    } catch (error) {
      await this.#send(base, { method: "DELETE" }).catch(() => undefined);
      throw error;
    }
  }

  trash(cursor?: string): Promise<TrashPage> {
    return this.#json(`/trash${query({ cursor })}`);
  }

  restore(itemId: string): Promise<unknown> {
    return this.#json(`/trash/${encodeURIComponent(itemId)}/restore`, { method: "POST" });
  }

  async purge(itemId: string): Promise<void> {
    await this.#send(`/trash/${encodeURIComponent(itemId)}`, { method: "DELETE" });
  }

  async emptyTrash(): Promise<void> {
    await this.#send("/trash", { method: "DELETE" });
  }

  quota(): Promise<Quota> {
    return this.#json("/quota");
  }

  shares(path: string): Promise<ShareItem[]> {
    return this.#json(`/shares${query({ path })}`);
  }

  createShare(draft: ShareDraft): Promise<ShareItem> {
    return this.#json("/shares", {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ type: "link", ...draft }),
    });
  }

  async deleteShare(shareId: string): Promise<void> {
    await this.#send(`/shares/${encodeURIComponent(shareId)}`, { method: "DELETE" });
  }

  syncInfo(): Promise<SyncInfo> {
    return this.#json("/sync-info");
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
