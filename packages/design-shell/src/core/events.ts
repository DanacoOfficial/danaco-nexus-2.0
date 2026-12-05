// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/events.ts
// Responsibility:   Implements events.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ProblemDetails, SessionExpiredSource, ThemePreference } from "./types.ts";

export const SHELL_EVENT = {
  appSwitch: "nexus-app-switch",
  searchSubmit: "nexus-search-submit",
  notificationsOpen: "nexus-notifications-open",
  accountAction: "nexus-account-action",
  themeChange: "nexus-theme-change",
  premiumUpgrade: "nexus-premium-upgrade",
  premiumDismiss: "nexus-premium-dismiss",
  agentOpen: "nexus-agent-open",
  extensionInvoke: "nexus-extension-invoke",
  sessionExpired: "nexus-session-expired",
  shellError: "nexus-shell-error",
} as const;

export type AccountAction = "profile" | "security" | "devices" | "help" | "logout";

export interface ShellEventDetails {
  "nexus-app-switch": { from: string; to: string; url: string };
  "nexus-search-submit": { query: string };
  "nexus-notifications-open": Record<string, never>;
  "nexus-account-action": { action: AccountAction };
  "nexus-theme-change": { theme: ThemePreference };
  "nexus-premium-upgrade": {
    problemType: string;
    reason: string;
    service: string;
    url: string | null;
  };
  "nexus-premium-dismiss": { problemType: string; reason: string; service: string };
  "nexus-agent-open": { extensionId: string; from: string };
  "nexus-extension-invoke": {
    extensionId: string;
    point: string;
    context: { app: string; type: string; id: string };
  };
  "nexus-session-expired": { source: SessionExpiredSource };
  "nexus-shell-error": { source: string; problem: ProblemDetails | null };
}

export type ShellEventName = keyof ShellEventDetails;

/** Zdarzenie powłoki: bąbelkuje i przechodzi przez cień; zwraca `false`, gdy je anulowano. */
export function dispatchShellEvent<Name extends ShellEventName>(
  target: EventTarget,
  name: Name,
  detail: ShellEventDetails[Name],
  cancelable = true,
): CustomEvent<ShellEventDetails[Name]> {
  const event = new CustomEvent(name, { detail, bubbles: true, composed: true, cancelable });
  target.dispatchEvent(event);
  return event;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
