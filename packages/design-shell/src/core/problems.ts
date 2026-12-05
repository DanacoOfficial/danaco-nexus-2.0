// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/problems.ts
// Responsibility:   Implements problems.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { format, pl } from "../messages/index.ts";
import { safeNavigationUrl } from "./urls.ts";
import type { ProblemDetails, ShellContext } from "./types.ts";

/** Zdarzenie na `window`, którym API aplikacji zgłasza powłoce problemy 402 i 429. */
export const PROBLEM_EVENT = "nexus-problem";

export type BannerKind = "premium-required" | "plan-limit";

export interface BannerUsage {
  used: number;
  limit: number;
  unit: string | null;
  label: string;
}

export interface BannerProps {
  kind: BannerKind;
  problemType: string;
  reason: string;
  service: string;
  title: string;
  detail: string | null;
  actionLabel: string;
  actionUrl: string | null;
  usage: BannerUsage | null;
}

const PROBLEM_BASE_PATH = "/problems/";

/** Funkcja zwraca końcowy segment typu problemu, na przykład z `https://…/problemy/premium-required` otrzymuje
/** `premium-required`. */
export function problemSlug(type: string): string {
  const index = type.lastIndexOf(PROBLEM_BASE_PATH);
  return index >= 0 ? type.slice(index + PROBLEM_BASE_PATH.length) : type;
}

function isProblem(value: unknown): value is ProblemDetails {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as ProblemDetails).type === "string"
  );
}

async function problemFromResponse(response: Response): Promise<ProblemDetails | null> {
  try {
    const body: unknown = await response.clone().json();
    return isProblem(body) ? { status: response.status, ...body } : null;
  } catch {
    return null;
  }
}

/**
 * Publikuje problem do powłoki. Przyjmuje gotowy obiekt albo odpowiedź HTTP z ciałem
 * `application/problem+json`; zwraca opublikowany problem, a `null`, gdy nie było czego publikować.
 */
export async function reportProblem(
  source: Response | ProblemDetails,
  target: EventTarget = globalThis,
): Promise<ProblemDetails | null> {
  const problem = source instanceof Response ? await problemFromResponse(source) : source;
  if (problem === null) return null;
  target.dispatchEvent(new CustomEvent<ProblemDetails>(PROBLEM_EVENT, { detail: problem }));
  return problem;
}

/** Czy powłoka pokazuje baner dla tego problemu. */
export function isBannerProblem(problem: ProblemDetails): boolean {
  const slug = problemSlug(problem.type);
  return slug === "premium-required" || slug === "plan-limit-exceeded";
}

function serviceName(service: string | undefined, context: ShellContext | null): string {
  if (service === undefined) return pl.banner.upgradeFallbackPlan;
  const fromRegistry = context?.apps.find((app) => app.id === service)?.product_name;
  const known = (pl.services as Readonly<Record<string, string>>)[service];
  return fromRegistry ?? known ?? service;
}

export function planName(plan: string | null | undefined): string {
  if (plan === null || plan === undefined || plan === "") return pl.banner.upgradeFallbackPlan;
  const known = (pl.plans as Readonly<Record<string, string>>)[plan];
  return known ?? plan.charAt(0).toLocaleUpperCase() + plan.slice(1);
}

interface PremiumTexts {
  title: string;
  action: string;
}

function premiumTexts(reason: string | undefined, service: string): PremiumTexts {
  const b = pl.banner;
  switch (reason) {
    case "account_unverified":
      return { title: b.confirmEmailTitle, action: b.confirmEmailAction };
    case "account_trial":
      return { title: b.trialTitle, action: b.trialAction };
    case "subscription_ended":
      return { title: b.endedTitle, action: b.endedAction };
    case "plan_not_business":
      return { title: format(b.businessTitle, { usługa: service }), action: b.businessAction };
    default:
      // Wartość nieznana albo brak zachowuje się jak `plan_without_ai` (zgodność w przód).
      return { title: format(b.withoutAiTitle, { usługa: service }), action: b.premiumAction };
  }
}

function usageOf(problem: ProblemDetails): BannerUsage | null {
  const { used, limit, unit } = problem;
  if (typeof used !== "number" || typeof limit !== "number" || limit <= 0) return null;
  const values = { used, limit, unit: unit ?? "" };
  const label = format(unit === undefined ? pl.banner.usageNoUnit : pl.banner.usage, values);
  return { used, limit, unit: unit ?? null, label };
}

type BannerBase = Pick<BannerProps, "problemType" | "service" | "reason" | "actionUrl">;

function premiumBanner(
  problem: ProblemDetails,
  base: BannerBase,
  context: ShellContext | null,
): BannerProps {
  const texts = premiumTexts(problem.reason, serviceName(problem.service, context));
  return {
    ...base,
    kind: "premium-required",
    title: texts.title,
    detail: problem.detail ?? null,
    actionLabel: texts.action,
    usage: null,
  };
}

function limitBanner(
  problem: ProblemDetails,
  base: BannerBase,
  context: ShellContext | null,
): BannerProps {
  const upgrade = context?.upgrade_to ?? null;
  return {
    ...base,
    kind: "plan-limit",
    title: problem.detail ?? pl.banner.limitTitle,
    detail: null,
    actionLabel:
      upgrade === null
        ? pl.banner.limitActionFallback
        : format(pl.banner.limitAction, { plan: planName(upgrade) }),
    usage: usageOf(problem),
  };
}

/**
 * Funkcja jest jedynym miejscem mapowania `type` i `reason` na tekst banera. Zwraca `null` dla problemów, które
 * nie mają banera. Przycisk prowadzi na `upgrade_url`, a bez niego na `links.premium`.
 */
export function bannerPropsFromProblem(
  problem: ProblemDetails,
  context: ShellContext | null = null,
): BannerProps | null {
  const slug = problemSlug(problem.type);
  if (slug !== "premium-required" && slug !== "plan-limit-exceeded") return null;
  const target =
    safeNavigationUrl(problem.upgrade_url) ?? safeNavigationUrl(context?.links.premium) ?? null;
  const base = {
    problemType: slug,
    service: problem.service ?? "",
    reason: problem.reason ?? "",
    actionUrl: target,
  };
  return slug === "premium-required"
    ? premiumBanner(problem, base, context)
    : limitBanner(problem, base, context);
}

const dismissed = new Set<string>();

function dismissKey(problem: Pick<BannerProps, "service" | "reason">): string {
  return `${problem.service}:${problem.reason}`;
}

/** Baner zamknięty przez użytkownika zostaje ukryty do końca sesji karty dla pary (usługa, powód). */
export function dismissBanner(problem: Pick<BannerProps, "service" | "reason">): void {
  dismissed.add(dismissKey(problem));
}

export function isBannerDismissed(problem: Pick<BannerProps, "service" | "reason">): boolean {
  return dismissed.has(dismissKey(problem));
}

/** Przywraca stan karty; używane wyłącznie w testach. */
export function resetDismissedBanners(): void {
  dismissed.clear();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
