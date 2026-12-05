// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/extensions.ts
// Responsibility:   Implements extensions.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { reportProblem } from "./problems.ts";
import { isSafeAbsoluteUrl, withQueryParam, type UrlPolicy } from "./urls.ts";
import { activeExtensions, isExtensionVisible } from "./visibility.ts";
import type { ExtensionDeclaration, ShellContext, ShellExtension } from "./types.ts";

export const INVOKE_EVENT = "nexus-extension-invoke";

export interface ExtensionInvokeDetail {
  extensionId: string;
  point: string;
  context: { app: string; type: string; id: string };
}

export interface ExtensionRequestOptions extends UrlPolicy {
  fetch?: typeof fetch;
  csrfHeader?: Readonly<Record<string, string>>;
}

const CSRF: Readonly<Record<string, string>> = { "X-Nexus-Request": "1" };

function send(options: ExtensionRequestOptions, url: string, init: RequestInit): Promise<Response> {
  return (options.fetch ?? globalThis.fetch)(url, init);
}

/** Funkcja zwraca identyfikator aplikacji gospodarza z trasy wylogowania kontekstu (`/api/<id>/v1/auth/logout`). */
export function appIdFromContext(context: ShellContext | null): string | null {
  const match = /^\/api\/([a-z]+)\/v1\/auth\/logout$/u.exec(context?.links.logout ?? "");
  return match?.[1] ?? null;
}

let tabSessionId: string | null = null;

/** Stały w obrębie karty i różny między kartami; służy do liczenia lejka. */
export function tabSession(): string {
  tabSessionId ??= globalThis.crypto.randomUUID();
  return tabSessionId;
}

const viewedPoints = new Set<string>();

/** Funkcja czyści stan karty i służy wyłącznie testom. */
export function resetTabState(): void {
  tabSessionId = null;
  viewedPoints.clear();
}

export type FunnelKind = "viewed" | "activated";

/** Funkcja dopuszcza wysłanie `viewed` raz na kartę i punkt, także przy ponownym zamontowaniu i kilku egzemplarzach. */
export function shouldSendFunnel(point: string, kind: FunnelKind): boolean {
  if (kind === "activated") return true;
  if (viewedPoints.has(point)) return false;
  viewedPoints.add(point);
  return true;
}

/** Zdarzenie lejka zaślepki do własnego BFF; błąd żądania nie blokuje przejścia na ofertę. */
export async function sendFunnelEvent(
  app: string,
  declaration: ExtensionDeclaration,
  kind: FunnelKind,
  options: ExtensionRequestOptions = {},
): Promise<void> {
  if (!shouldSendFunnel(declaration.id, kind)) return;
  try {
    await send(options, `/api/${app}/v1/premium-extension-events`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...(options.csrfHeader ?? CSRF) },
      body: JSON.stringify({
        extension_id: declaration.id,
        kind,
        surface: declaration.place.surface,
        session_id: tabSession(),
      }),
    });
  } catch {
    // Lejek jest miernikiem; jego awaria nie może zatrzymać użytkownika.
  }
}

/** Funkcja zwraca adres oferty z parametrem `from` równym identyfikatorowi punktu. */
export function premiumTarget(context: ShellContext | null, extensionId: string): string | null {
  const premium = context?.links.premium;
  return premium === undefined ? null : withQueryParam(premium, "from", extensionId);
}

export type InvokeResult =
  | { kind: "accepted"; eventsUrl: string | null; presentation: string | null }
  | { kind: "problem" }
  | { kind: "error" };

export interface InvokeInput {
  entry: ShellExtension;
  context: ShellContext;
  resource: { app: string; type: string; id: string };
  input?: unknown;
}

function serviceUrl(entry: ShellExtension, context: ShellContext, policy: UrlPolicy): URL | null {
  const base = context.apps.find((app) => app.id === entry.service)?.url;
  if (!isSafeAbsoluteUrl(base, policy)) return null;
  const target = new URL(entry.action.path, base);
  return target.origin === new URL(base).origin ? target : null;
}

function eventsUrlOf(body: unknown, base: URL, policy: UrlPolicy): string | null {
  const raw = (body as { events_url?: unknown } | null)?.events_url;
  if (typeof raw !== "string") return null;
  const resolved = new URL(raw, base).toString();
  return new URL(resolved).origin === base.origin && isSafeAbsoluteUrl(resolved, policy)
    ? resolved
    : null;
}

function mayInvoke(entry: ShellExtension, context: ShellContext): boolean {
  return (
    isExtensionVisible(entry.point, context) &&
    activeExtensions(entry.point, context).some((item) => item.id === entry.id)
  );
}

function requestInit(
  { entry, resource, input }: InvokeInput,
  options: ExtensionRequestOptions,
): RequestInit {
  return {
    method: entry.action.method,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": globalThis.crypto.randomUUID(),
      ...(options.csrfHeader ?? CSRF),
    },
    body: JSON.stringify({
      extension_id: entry.id,
      context: { app: resource.app, type: resource.type, data: { id: resource.id } },
      input: input ?? null,
    }),
  };
}

async function acceptedResult(
  response: Response,
  target: URL,
  policy: UrlPolicy,
): Promise<InvokeResult> {
  const body: unknown = await response.json().catch(() => null);
  const presentation = (body as { presentation?: unknown } | null)?.presentation;
  return {
    kind: "accepted",
    eventsUrl: eventsUrlOf(body, target, policy),
    presentation: typeof presentation === "string" ? presentation : null,
  };
}

/**
 * Funkcja wykonuje działanie punktu: jedno `POST` na adres usługi. Konto bez dostępu nie wysyła
 * żadnego żądania, także gdy kontekst błędnie zawiera wpis `extensions`.
 */
export async function invokeExtension(
  input: InvokeInput,
  options: ExtensionRequestOptions = {},
): Promise<InvokeResult> {
  const { entry, context } = input;
  if (!mayInvoke(entry, context)) return { kind: "error" };
  const target = serviceUrl(entry, context, options);
  if (target === null) return { kind: "error" };
  let response: Response;
  try {
    response = await send(options, target.toString(), requestInit(input, options));
  } catch {
    return { kind: "error" };
  }
  if (response.status === 202) return acceptedResult(response, target, options);
  const reported = await reportProblem(response);
  return reported === null ? { kind: "error" } : { kind: "problem" };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
