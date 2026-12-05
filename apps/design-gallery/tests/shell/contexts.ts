// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/contexts.ts
// Responsibility:   Implements contexts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { assertValidContext, readFixture } from "./contracts.ts";

export type Json = Record<string, unknown>;

export type FixtureName =
  "free" | "trial" | "unverified" | "personal-premium" | "business-member" | "degraded-billing";

const GALLERY_POINTS = ["toolbar", "menu", "panel", "empty", "search", "dashboard"] as const;

/** Funkcja zwraca wpisy `extensions` dla punktów galerii, w kształcie schematu `ShellContext`. */
export function galleryExtensions(): Json[] {
  return GALLERY_POINTS.map((name) => ({
    id: `agent.gallery.${name}`,
    point: `home.gallery.${name}`,
    service: "agent",
    label: "Podsumuj",
    icon: "action-summarize",
    action: { method: "POST", path: "/api/agent/v1/actions", kind: "gallery.summarize" },
  }));
}

/** Funkcja zwraca kontekst z pliku wzorcowego przeniesiony do aplikacji `app` (trasy wylogowania, pomocy i awatara). */
export function contextFor(app: string, name: FixtureName, patch: Json = {}): Json {
  const base = structuredClone(readFixture("valid", `${name}.json`)) as Json;
  const source = String((base["links"] as Json)["logout"]).split("/")[2] ?? "calendar";
  const swap = (value: string): string =>
    value.replaceAll(`/${source}/`, `/${app}/`).replace(`from=${source}`, `from=${app}`);
  base["links"] = Object.fromEntries(
    Object.entries(base["links"] as Json).map(([key, value]) => [
      key,
      typeof value === "string" ? swap(value) : value,
    ]),
  );
  const picture = (base["user"] as Json)["picture_url"];
  if (typeof picture === "string")
    (base["user"] as Json)["picture_url"] = `/api/${app}/v1/shell/avatar`;
  base["apps"] = (base["apps"] as Json[]).filter((entry) => entry["status"] === "available");
  if ((base["services"] as string[]).includes("agent")) base["extensions"] = galleryExtensions();
  return assertValidContext({ ...base, ...patch });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
