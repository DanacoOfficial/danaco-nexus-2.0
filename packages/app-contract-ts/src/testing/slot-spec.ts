// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/slot-spec.ts
// Responsibility:   Implements slot-spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type FreeBehavior = "hidden" | "teaser";
export type SlotMode = "active" | "teaser" | "hidden";
export type FunnelKind = "viewed" | "activated";

export interface SlotDeclaration {
  id: string;
  app: string;
  place: { surface: string; placement: string };
  free_behavior: FreeBehavior;
  premium_provider: string;
  data: { name: string; type: string; required: boolean }[];
}

export interface ShellExtension {
  id: string;
  point: string;
  service: string;
  label: string;
  icon: string;
  action: { method: string; path: string; kind: string };
}

export interface SlotShellContext {
  plan: string;
  services: string[];
  apps: { id: string; url: string; kind: string }[];
  extensions: ShellExtension[];
  links: { premium: string };
}

export function eventsPath(app: string): string {
  return `/api/${app}/v1/premium-extension-events`;
}

export function findVisibleExtension(point: string, context: SlotShellContext): ShellExtension | undefined {
  if (context.plan !== "premium") return undefined;
  return context.extensions.find((entry) => entry.point === point && context.services.includes(entry.service));
}

export function resolveSlotMode(declaration: SlotDeclaration, context: SlotShellContext): SlotMode {
  if (findVisibleExtension(declaration.id, context)) return "active";
  return declaration.free_behavior === "teaser" ? "teaser" : "hidden";
}

export function premiumOfferUrl(context: SlotShellContext, extensionId: string): string {
  const offer = new URL(context.links.premium);
  offer.searchParams.set("from", extensionId);
  return offer.toString();
}

export function actionUrl(context: SlotShellContext, extension: ShellExtension): string {
  const service = context.apps.find((app) => app.id === extension.service);
  if (!service) throw new Error(`Brak usługi ${extension.service} w context.apps`);
  return new URL(extension.action.path, service.url).toString();
}

export function serviceOrigins(context: SlotShellContext): string[] {
  return context.apps.filter((app) => app.kind === "premium").map((app) => new URL(app.url).origin);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
