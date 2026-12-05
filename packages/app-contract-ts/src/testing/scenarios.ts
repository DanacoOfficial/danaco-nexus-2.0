// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/scenarios.ts
// Responsibility:   Implements scenarios.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { SlotScenario } from "./harness.js";
import type { ShellExtension, SlotDeclaration, SlotShellContext } from "./slot-spec.js";

export interface BaseContexts {
  free: SlotShellContext;
  premium: SlotShellContext;
}

export type OriginResolver = (app: string) => string;

const defaultOrigin: OriginResolver = (app) => `https://${app}.danaco-nexus.pl`;

function extensionFor(declaration: SlotDeclaration): ShellExtension {
  const service = declaration.premium_provider;
  return {
    id: declaration.id,
    point: declaration.id,
    service,
    label: `Działanie ${declaration.id}`,
    icon: "sparkles",
    action: { method: "POST", path: `/api/${service}/v1/actions`, kind: "inline" },
  };
}

function withService(context: SlotShellContext, service: string, origin: string): SlotShellContext {
  const apps = context.apps.some((app) => app.id === service)
    ? context.apps
    : [...context.apps, { id: service, url: `${origin}/`, kind: "premium" }];
  return { ...context, apps };
}

/** Składa konteksty jednego punktu z kontekstów Free i Premium (pliki `contracts/shell-context/fixtures/valid`). */
export function buildScenario(
  declaration: SlotDeclaration,
  base: BaseContexts,
  originOf: OriginResolver = defaultOrigin,
): SlotScenario {
  const service = declaration.premium_provider;
  const serviceOrigin = originOf(service);
  const extension = extensionFor(declaration);
  const free = withService(base.free, service, serviceOrigin);
  const premiumBase = withService(base.premium, service, serviceOrigin);
  const premium = {
    ...premiumBase,
    services: [...new Set([...premiumBase.services, service])],
    extensions: [extension],
  };
  return {
    name: `${declaration.id} (${declaration.free_behavior})`,
    declaration,
    currentApp: declaration.app,
    appOrigin: originOf(declaration.app),
    contexts: {
      free: { ...free, extensions: [] },
      premium,
      premiumWithoutService: { ...premium, services: premium.services.filter((entry) => entry !== service), extensions: [] },
      freeWithExtension: { ...free, services: [], extensions: [extension] },
      premiumWithExtensionOnly: { ...premium, services: premium.services.filter((entry) => entry !== service) },
    },
  };
}

export function buildScenarios(
  declarations: SlotDeclaration[],
  base: BaseContexts,
  originOf: OriginResolver = defaultOrigin,
): SlotScenario[] {
  return declarations.map((declaration) => buildScenario(declaration, base, originOf));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
