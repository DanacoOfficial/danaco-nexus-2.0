// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/data-source.ts
// Responsibility:   Implements data-source.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  browserStorage,
  clearCache,
  DEFAULT_CACHE_KEY,
  readCache,
  writeCache,
  type CacheStorage,
} from "./cache.ts";
import { parseShellContext } from "./context.ts";
import { reportProblem } from "./problems.ts";
import { safeNavigationUrl, type UrlPolicy } from "./urls.ts";
import type {
  ProblemDetails,
  SessionExpiredSource,
  ShellPreferences,
  ShellState,
  ThemePreference,
} from "./types.ts";

export const DEFAULT_REFRESH_AFTER_MS = 60_000;
export const DEFAULT_CSRF_HEADER: Readonly<Record<string, string>> = { "X-Nexus-Request": "1" };

export interface ShellDataSourceOptions extends UrlPolicy {
  /** Identyfikator aplikacji gospodarza; wyznacza domyślne trasy. */
  currentApp: string;
  contextUrl?: string;
  preferencesUrl?: string;
  logoutUrl?: string;
  csrfHeader?: Readonly<Record<string, string>>;
  refreshAfterMs?: number;
  fetch?: typeof fetch;
  cacheKey?: string;
  /** Magazyn pamięci podręcznej; `null` wyłącza pamięć podręczną. */
  storage?: CacheStorage | null;
  now?: () => number;
}

export type SaveResult =
  | { ok: true; preferences: Pick<ShellPreferences, "version" | "theme" | "reduced_motion"> }
  | { ok: false; reason: "offline" | "conflict" | "expired" | "error" };

export type LogoutResult =
  { ok: true; redirectUrl: string } | { ok: false; reason: "offline" | "error" };

export type ShellListener = (state: ShellState) => void;

export interface ShellDataSource {
  readonly currentApp: string;
  readonly contextUrl: string;
  readonly preferencesUrl: string;
  /** Metoda zwraca trasę wylogowania: z kontekstu, a bez niego domyślną trasę BFF aplikacji. */
  logoutUrl(): string;
  getState(): ShellState;
  loadContext(): Promise<ShellState>;
  savePreferences(change: { theme: ThemePreference }): Promise<SaveResult>;
  logout(): Promise<LogoutResult>;
  subscribe(listener: ShellListener): () => void;
}

function offlineNow(): boolean {
  return typeof navigator !== "undefined" && !navigator.onLine;
}

async function readProblem(response: Response): Promise<ProblemDetails> {
  try {
    const body = (await response.json()) as Partial<ProblemDetails> | null;
    return { type: "about:blank", status: response.status, ...body };
  } catch {
    return { type: "about:blank", status: response.status };
  }
}

interface ResolvedOptions {
  currentApp: string;
  contextUrl: string;
  preferencesUrl: string;
  logoutUrl: string | undefined;
  csrfHeader: Readonly<Record<string, string>>;
  refreshAfterMs: number;
  cacheKey: string;
  storage: CacheStorage | null;
  now: () => number;
  send: typeof fetch;
  urlPolicy: UrlPolicy;
}

function resolveOptions(options: ShellDataSourceOptions): ResolvedOptions {
  const { currentApp } = options;
  return {
    currentApp,
    contextUrl: options.contextUrl ?? `/api/${currentApp}/v1/shell/context`,
    preferencesUrl: options.preferencesUrl ?? `/api/${currentApp}/v1/shell/preferences`,
    logoutUrl: options.logoutUrl,
    csrfHeader: options.csrfHeader ?? DEFAULT_CSRF_HEADER,
    refreshAfterMs: options.refreshAfterMs ?? DEFAULT_REFRESH_AFTER_MS,
    cacheKey: options.cacheKey ?? DEFAULT_CACHE_KEY,
    storage: options.storage === undefined ? browserStorage() : options.storage,
    now: options.now ?? Date.now,
    send: (input, init) => (options.fetch ?? globalThis.fetch)(input, init),
    urlPolicy: { allowLocalhost: options.allowLocalhost === true },
  };
}

type SavedPreferences = Pick<ShellPreferences, "version" | "theme" | "reduced_motion">;

class Source implements ShellDataSource {
  readonly #o: ResolvedOptions;
  readonly #listeners = new Set<ShellListener>();
  #state: ShellState;
  #inflight: Promise<ShellState> | null = null;
  #detach: (() => void) | null = null;

  constructor(options: ShellDataSourceOptions) {
    this.#o = resolveOptions(options);
    this.#state = {
      status: "loading",
      context: null,
      cached: readCache(this.#o.storage, this.#o.cacheKey, this.#o.now()),
      problem: null,
      sessionExpired: null,
      fetchedAt: null,
    };
  }

  get currentApp(): string {
    return this.#o.currentApp;
  }

  get contextUrl(): string {
    return this.#o.contextUrl;
  }

  get preferencesUrl(): string {
    return this.#o.preferencesUrl;
  }

  logoutUrl(): string {
    return (
      this.#o.logoutUrl ??
      this.#state.context?.links.logout ??
      `/api/${this.#o.currentApp}/v1/auth/logout`
    );
  }

  getState(): ShellState {
    return this.#state;
  }

  #set(next: Partial<ShellState>): ShellState {
    this.#state = { ...this.#state, ...next };
    for (const listener of [...this.#listeners]) listener(this.#state);
    return this.#state;
  }

  #expire(source: SessionExpiredSource): ShellState {
    clearCache(this.#o.storage, this.#o.cacheKey);
    return this.#set({ status: "error", context: null, cached: null, sessionExpired: source });
  }

  #unavailable(problem: ProblemDetails | null): ShellState {
    const hasData = this.#state.cached !== null || this.#state.context !== null;
    return this.#set({ status: hasData ? "offline" : "error", problem });
  }

  async #fetchContext(): Promise<ShellState> {
    if (offlineNow()) return this.#unavailable(null);
    let response: Response;
    try {
      response = await this.#o.send(this.#o.contextUrl, {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
    } catch {
      return this.#unavailable(null);
    }
    if (response.status === 401) return this.#expire("context");
    if (!response.ok) return this.#unavailable(await readProblem(response));
    const body: unknown = await response.json().catch(() => null);
    const context = parseShellContext(body, this.#o.urlPolicy);
    if (context === null)
      return this.#unavailable({ type: "about:blank", title: "invalid-context" });
    writeCache(this.#o.storage, this.#o.cacheKey, context, this.#o.now());
    return this.#set({
      status: "ready",
      context,
      problem: null,
      sessionExpired: null,
      fetchedAt: this.#o.now(),
    });
  }

  loadContext(): Promise<ShellState> {
    this.#inflight ??= this.#fetchContext().finally(() => {
      this.#inflight = null;
    });
    return this.#inflight;
  }

  readonly #refreshIfStale = (): void => {
    if (document.visibilityState !== "visible") return;
    const { fetchedAt } = this.#state;
    const age = fetchedAt === null ? Infinity : this.#o.now() - fetchedAt;
    if (age >= this.#o.refreshAfterMs) void this.loadContext();
  };

  readonly #onOnline = (): void => {
    void this.loadContext();
  };

  readonly #onOffline = (): void => {
    if (this.#state.status === "ready") this.#set({ status: "offline" });
  };

  #attach(): void {
    document.addEventListener("visibilitychange", this.#refreshIfStale);
    window.addEventListener("online", this.#onOnline);
    window.addEventListener("offline", this.#onOffline);
    this.#detach = () => {
      document.removeEventListener("visibilitychange", this.#refreshIfStale);
      window.removeEventListener("online", this.#onOnline);
      window.removeEventListener("offline", this.#onOffline);
    };
  }

  subscribe(listener: ShellListener): () => void {
    this.#listeners.add(listener);
    if (this.#listeners.size === 1) this.#attach();
    return () => {
      this.#listeners.delete(listener);
      if (this.#listeners.size === 0) {
        this.#detach?.();
        this.#detach = null;
      }
    };
  }

  #headers(extra: Record<string, string> = {}): Record<string, string> {
    return { Accept: "application/json", ...this.#o.csrfHeader, ...extra };
  }

  #patchTheme(theme: ThemePreference): Promise<Response> {
    const version = this.#state.context?.preferences.version;
    return this.#o.send(this.#o.preferencesUrl, {
      method: "PATCH",
      credentials: "same-origin",
      headers: this.#headers({
        "Content-Type": "application/json",
        ...(version === undefined ? {} : { "If-Match": `"${String(version)}"` }),
      }),
      body: JSON.stringify({ theme }),
    });
  }

  #applySaved(preferences: SavedPreferences): void {
    const context = this.#state.context;
    if (context === null) return;
    this.#set({ context: { ...context, preferences: { ...context.preferences, ...preferences } } });
  }

  async savePreferences(change: { theme: ThemePreference }): Promise<SaveResult> {
    if (offlineNow()) return { ok: false, reason: "offline" };
    for (let attempt = 0; attempt < 2; attempt += 1) {
      let response: Response;
      try {
        response = await this.#patchTheme(change.theme);
      } catch {
        return { ok: false, reason: "error" };
      }
      if (response.status === 401) {
        this.#expire("preferences");
        return { ok: false, reason: "expired" };
      }
      if (response.status === 412) {
        await this.loadContext();
        continue;
      }
      if (!response.ok) return { ok: false, reason: "error" };
      const preferences = (await response.json()) as SavedPreferences;
      this.#applySaved(preferences);
      return { ok: true, preferences };
    }
    return { ok: false, reason: "conflict" };
  }

  #redirectAfterLogout(body: { logout_url?: unknown } | null): string {
    const fromServer = safeNavigationUrl(body?.logout_url, this.#o.urlPolicy);
    const home = safeNavigationUrl(this.#state.context?.links.home, this.#o.urlPolicy);
    return fromServer ?? home ?? "/";
  }

  async logout(): Promise<LogoutResult> {
    if (offlineNow() || this.#state.status === "offline") return { ok: false, reason: "offline" };
    let response: Response;
    try {
      response = await this.#o.send(this.logoutUrl(), {
        method: "POST",
        credentials: "same-origin",
        headers: this.#headers(),
      });
    } catch {
      return { ok: false, reason: "error" };
    }
    if (!response.ok && response.status !== 401) {
      void reportProblem(await readProblem(response));
      return { ok: false, reason: "error" };
    }
    const body = (await response.json().catch(() => null)) as { logout_url?: unknown } | null;
    const redirectUrl = this.#redirectAfterLogout(body);
    clearCache(this.#o.storage, this.#o.cacheKey);
    return { ok: true, redirectUrl };
  }
}

/** Funkcja tworzy źródło danych powłoki: jedno żądanie do własnego pochodzenia aplikacji, bez tokenów. */
export function createShellDataSource(options: ShellDataSourceOptions): ShellDataSource {
  return new Source(options);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
