// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/view.ts
// Responsibility:   Implements view.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { pl } from "../messages/index.ts";
import { safeNavigationUrl, type UrlPolicy } from "./urls.ts";
import type {
  ProblemDetails,
  ShellApp,
  ShellCache,
  ShellContext,
  ShellLinks,
  ShellState,
  ShellStatus,
  ThemePreference,
} from "./types.ts";
import { isExtensionVisible, AGENT_BAR_POINT } from "./visibility.ts";

export interface ViewUser {
  name: string;
  initials: string;
  email: string | null;
  pictureUrl: string | null;
}

export interface ShellView {
  status: ShellStatus;
  currentApp: string;
  productName: string;
  currentIcon: string | null;
  ownApps: ShellApp[];
  premiumApps: ShellApp[];
  /** Konto bez usług Premium widzi jedną pozycję „Nexus Premium” zamiast zablokowanych aplikacji. */
  premiumEntry: boolean;
  /** Przełącznik pokazuje komunikat o błędzie i przycisk ponowienia zamiast listy. */
  listFailed: boolean;
  user: ViewUser | null;
  planLabel: string | null;
  agentVisible: boolean;
  unreadCount: number | null;
  theme: ThemePreference;
  links: Partial<ShellLinks>;
  offline: boolean;
  sessionExpired: boolean;
  problem: ProblemDetails | null;
  searchUrl: string | null;
  context: ShellContext | null;
}

/** Wartości, którymi aplikacja gospodarza nadpisuje dane z kontekstu (właściwości powłoki). */
export interface ViewOverrides extends UrlPolicy {
  context?: ShellContext | null;
  unreadCount?: number | null;
  theme?: ThemePreference;
  status?: ShellStatus;
  problem?: ProblemDetails | null;
  searchUrl?: string;
  links?: Partial<ShellLinks>;
}

const PLAN_LABELS = {
  free: pl.account.planFree,
  standard: pl.account.planStandard,
  premium: pl.account.planPremium,
} as const;

function isShown(app: ShellApp): boolean {
  return app.status === "available" && (app.state === "available" || app.state === "maintenance");
}

function bySortOrder(first: ShellApp, second: ShellApp): number {
  return first.position - second.position || first.order - second.order;
}

function appsOf(source: ShellContext | ShellCache | null): ShellApp[] {
  return (source?.apps ?? []).filter(isShown).sort(bySortOrder);
}

function userOf(context: ShellContext | null, cache: ShellCache | null): ViewUser | null {
  if (context !== null) {
    const { user } = context;
    return {
      name: user.name,
      initials: user.initials,
      email: user.email,
      pictureUrl: user.picture_url,
    };
  }
  return cache === null ? null : { ...cache.user, email: null, pictureUrl: null };
}

function searchTemplate(override: string | undefined, apps: readonly ShellApp[]): string | null {
  if (override !== undefined) return override;
  const search = apps.find((app) => app.id === "search");
  return search === undefined ? null : `${search.url}?q={q}`;
}

/** Adres wyszukiwania dla zapytania; szablon musi zawierać `{q}` i dawać bezpieczny adres. */
export function searchTarget(
  template: string | null,
  query: string,
  policy: UrlPolicy = {},
): string | null {
  if (template === null || !template.includes("{q}")) return null;
  return safeNavigationUrl(template.replace("{q}", encodeURIComponent(query)), policy);
}

function currentAppOf(source: ShellContext | ShellCache | null, id: string): ShellApp | null {
  return (source?.apps ?? []).find((app) => app.id === id) ?? null;
}

function productNameOf(current: ShellApp | null, currentApp: string): string {
  return (
    current?.product_name ??
    (pl.appNames as Readonly<Record<string, string>>)[currentApp] ??
    currentApp
  );
}

function statusOf(state: ShellState, overrides: ViewOverrides): ShellStatus {
  return overrides.status ?? (overrides.context ? "ready" : state.status);
}

function ownAppsOf(
  ownApps: ShellApp[],
  links: Partial<ShellLinks>,
  status: ShellStatus,
): ShellApp[] {
  const noListYet = ownApps.length === 0 && status === "error";
  return noListYet && links.home !== undefined ? [homeApp(links.home)] : ownApps;
}

function unreadCountOf(overrides: ViewOverrides, context: ShellContext | null): number | null {
  return overrides.unreadCount !== undefined
    ? overrides.unreadCount
    : (context?.unread_count ?? null);
}

function premiumEntryOf(
  apps: ShellContext | ShellCache | null,
  premiumApps: readonly ShellApp[],
  links: Partial<ShellLinks>,
): boolean {
  return apps !== null && premiumApps.length === 0 && links.premium !== undefined;
}

function linksOf(context: ShellContext | null, overrides: ViewOverrides): Partial<ShellLinks> {
  return { ...context?.links, ...overrides.links };
}

function isListFailed(status: ShellStatus, apps: ShellContext | ShellCache | null): boolean {
  return status === "error" && apps === null;
}

function planLabelOf(plan: ShellContext["plan"] | null): string | null {
  return plan === null ? null : PLAN_LABELS[plan];
}

function themeOf(overrides: ViewOverrides, context: ShellContext | null): ThemePreference {
  return overrides.theme ?? context?.preferences.theme ?? "system";
}

/** Z jednego stanu źródła danych (albo kontekstu przekazanego przez aplikację) składa widok paska. */
export function buildShellView(
  currentApp: string,
  state: ShellState,
  overrides: ViewOverrides = {},
): ShellView {
  const context = overrides.context ?? state.context;
  const cache = context === null ? state.cached : null;
  const apps = context ?? cache;
  const status = statusOf(state, overrides);
  const all = appsOf(apps);
  const current = currentAppOf(apps, currentApp);
  const premiumApps = all.filter((app) => app.kind === "premium");
  const links = linksOf(context, overrides);
  return {
    status,
    currentApp,
    productName: productNameOf(current, currentApp),
    currentIcon: current?.icon ?? null,
    ownApps: ownAppsOf(
      all.filter((app) => app.kind !== "premium"),
      links,
      status,
    ),
    premiumApps,
    premiumEntry: premiumEntryOf(apps, premiumApps, links),
    listFailed: isListFailed(status, apps),
    user: userOf(context, cache),
    planLabel: planLabelOf(apps?.plan ?? null),
    agentVisible: isExtensionVisible(AGENT_BAR_POINT, apps),
    unreadCount: unreadCountOf(overrides, context),
    theme: themeOf(overrides, context),
    links,
    offline: status === "offline",
    sessionExpired: state.sessionExpired !== null,
    problem: overrides.problem ?? null,
    searchUrl: searchTemplate(overrides.searchUrl, all),
    context,
  };
}

function homeApp(url: string): ShellApp {
  return {
    id: "home",
    product_name: pl.appNames.home,
    kind: "home",
    category: "",
    summary: "",
    url,
    icon: "app-home",
    plan: "free",
    order: 0,
    status: "available",
    state: "available",
    maintenance_message: null,
    position: 0,
    pinned: true,
  };
}

/** Funkcja zwraca adres ikony aplikacji z `@nexus/design-brand`, serwowanej z pochodzenia aplikacji gospodarza. */
export function defaultAppIconUrl(icon: string): string {
  return `/brand/icons/app/${icon.replace(/^app-/u, "")}.svg`;
}

/** Właściwości powłoki i stan lokalny, z których składają się nadpisania widoku. */
export interface ViewInputs {
  context?: ShellContext | null | undefined;
  unreadCount?: number | null | undefined;
  status?: ShellStatus | undefined;
  searchUrl?: string | undefined;
  links?: Partial<ShellLinks> | undefined;
  theme?: ThemePreference | undefined;
  localTheme: ThemePreference | null;
  problem: ProblemDetails | null;
  allowLocalhost: boolean;
}

function definedOnly<K extends keyof ViewOverrides>(
  key: K,
  value: ViewOverrides[K] | undefined,
): Partial<ViewOverrides> {
  return value === undefined ? {} : { [key]: value };
}

/** Nadpisania widoku z właściwości powłoki; wspólne dla React i Lit, żeby oba warianty liczyły to samo. */
export function viewOverrides(state: ShellState, inputs: ViewInputs): ViewOverrides {
  const accountTheme = state.context?.preferences.theme ?? inputs.context?.preferences.theme;
  return {
    ...definedOnly("context", inputs.context),
    ...definedOnly("unreadCount", inputs.unreadCount),
    ...definedOnly("status", inputs.status),
    ...definedOnly("searchUrl", inputs.searchUrl),
    ...definedOnly("links", inputs.links),
    theme: inputs.theme ?? inputs.localTheme ?? accountTheme ?? "system",
    problem: inputs.problem,
    allowLocalhost: inputs.allowLocalhost,
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
