// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Typy kontraktu powłoki: odpowiedź trasy `shell/context` aplikacji gospodarza (schemat `shell-context.schema.json`). */

export type ThemePreference = "system" | "light" | "dark";

export type ShellStatus = "loading" | "ready" | "offline" | "error";

export type PlanId = "free" | "standard" | "premium";

export interface ShellUser {
  name: string;
  email: string;
  email_verified: boolean;
  initials: string;
  picture_url: string | null;
}

export type AppKind = "home" | "free" | "premium";

export interface ShellApp {
  id: string;
  product_name: string;
  kind: AppKind;
  category: string;
  summary: string;
  url: string;
  icon: string;
  plan: PlanId;
  order: number;
  status: "available" | "planned";
  state: "available" | "locked" | "maintenance" | "hidden";
  maintenance_message: string | null;
  position: number;
  pinned: boolean;
}

export interface ShellExtensionAction {
  method: string;
  path: string;
  kind: string;
}

export interface ShellExtension {
  id: string;
  point: string;
  service: string;
  label: string;
  icon: string;
  action: ShellExtensionAction;
}

export interface ShellPreferences {
  version: number;
  theme: ThemePreference;
  reduced_motion: boolean;
  language: string;
  time_zone: string;
  start_app: string | null;
  date_format: string;
  week_start: number;
  single_key_shortcuts: boolean;
}

export interface ShellLinks {
  home: string;
  profile: string;
  security: string;
  devices: string;
  billing: string;
  help: string;
  support: string;
  notifications: string;
  premium: string;
  logout: string;
}

export interface ShellContext {
  context_version: 1;
  user: ShellUser;
  plan: PlanId;
  active: boolean;
  tier: string;
  org_id: string | null;
  paid_state: "none" | "active" | "grace";
  upgrade_to: string | null;
  services: string[];
  registry_version: string;
  apps: ShellApp[];
  extensions: ShellExtension[];
  preferences: ShellPreferences;
  unread_count: number | null;
  links: ShellLinks;
  degraded: ("billing" | "notifications" | "registry")[];
}

/** Interfejs opisuje zawartość pamięci podręcznej powłoki: bez adresu e-mail, identyfikatora konta i awatara. */
export interface ShellCache {
  version: 1;
  fetchedAt: number;
  registry_version: string;
  apps: ShellApp[];
  user: { name: string; initials: string };
  plan: PlanId;
  services: string[];
}

/** Interfejs opisuje problem RFC 9457 z rozszerzeniami używanymi przez powłokę. */
export interface ProblemDetails {
  type: string;
  title?: string;
  status?: number;
  detail?: string;
  instance?: string;
  request_id?: string;
  service?: string;
  reason?: string;
  upgrade_url?: string;
  required_tier?: string;
  limit?: number;
  used?: number;
  unit?: string;
  plan?: string;
}

export type SessionExpiredSource = "context" | "preferences" | "logout";

export interface ShellState {
  status: ShellStatus;
  context: ShellContext | null;
  cached: ShellCache | null;
  problem: ProblemDetails | null;
  sessionExpired: SessionExpiredSource | null;
  fetchedAt: number | null;
}

export type Placement =
  "toolbar" | "context_menu" | "side_panel" | "empty_state" | "search_results" | "dashboard_card";

export interface ExtensionDeclaration {
  id: string;
  app: string;
  place: { surface: "web" | "browser"; view: string; anchor: string; placement: Placement };
  title_key?: string;
  free_behavior: "hidden" | "teaser";
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
