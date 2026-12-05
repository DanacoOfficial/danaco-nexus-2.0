// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/context.ts
// Responsibility:   Implements context.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { isSafeAbsoluteUrl, isSameOriginPath, type UrlPolicy } from "./urls.ts";
import type { ShellApp, ShellContext, ShellExtension } from "./types.ts";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isApp(value: unknown, policy: UrlPolicy): value is ShellApp {
  if (!isRecord(value)) return false;
  return (
    typeof value["id"] === "string" &&
    typeof value["product_name"] === "string" &&
    typeof value["icon"] === "string" &&
    isSafeAbsoluteUrl(value["url"], policy)
  );
}

function isExtension(value: unknown): value is ShellExtension {
  if (!isRecord(value)) return false;
  const action = value["action"];
  return (
    typeof value["id"] === "string" &&
    typeof value["point"] === "string" &&
    typeof value["service"] === "string" &&
    typeof value["label"] === "string" &&
    isRecord(action) &&
    typeof action["method"] === "string" &&
    typeof action["path"] === "string"
  );
}

function hasSections(value: Record<string, unknown>): boolean {
  return (
    isRecord(value["user"]) &&
    isRecord(value["links"]) &&
    isRecord(value["preferences"]) &&
    Array.isArray(value["apps"]) &&
    Array.isArray(value["services"])
  );
}

function hasIdentity(user: Record<string, unknown>, links: Record<string, unknown>): boolean {
  return (
    typeof user["name"] === "string" &&
    typeof user["initials"] === "string" &&
    typeof links["home"] === "string" &&
    isSameOriginPath(links["logout"])
  );
}

/**
 * Przyjmuje odpowiedź BFF jako `ShellContext` albo zwraca `null`. Wpisy rejestru z adresem
 * innym niż `https:` są pomijane pojedynczo, bo jeden zły wpis nie może wyłączyć całego paska.
 */
export function parseShellContext(value: unknown, policy: UrlPolicy = {}): ShellContext | null {
  if (!isRecord(value) || value["context_version"] !== 1 || !hasSections(value)) return null;
  const { user, links, apps: rawApps, extensions: rawExtensions } = value;
  if (!hasIdentity(user as Record<string, unknown>, links as Record<string, unknown>)) {
    return null;
  }
  const apps = (rawApps as unknown[]).filter((app): app is ShellApp => isApp(app, policy));
  const extensions = Array.isArray(rawExtensions) ? rawExtensions.filter(isExtension) : [];
  return { ...(value as unknown as ShellContext), apps, extensions };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
